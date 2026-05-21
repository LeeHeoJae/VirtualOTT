import json
import threading
import random
from socket import *

from utils.packet import Packet


# request: {
#     'type' : 'STREAM_REQUEST',
#     'transaction_id' : N,
#     'movie_id' : 1,
#     'encoding' : 'HQ' 맞는지 체크용
#     'tN' : <xx:yy:zz:abc> 재생중인 청크의 끝 지점
# } -> {
#     'type' : 'STREAM_REPLY',
#     'transaction_id' : N,
#     'movie_id' : 1,
#     'encoding' : 'HQ',
#     'chunk' : '<xx:yy:zz:abc, xx:yy:zz:abc>'
# }
# request: {
#     'type' : 'STREAM_STOP',
#     'transaction_id' : N,
#     'movie_id' : 1,
#     'encoding' : 'HQ'
# } -> { stop reply를 보내야 할까? 일단 안 보내기
#     'type' : 'STREAM_STOP_REPLY',
#     'transaction_id' : N,
#     'movie_id' : 1,
#     'encoding' : 'HQ',
# }


class StreamingServer:
    def __init__(self, encoding, port):
        self.session = {}
        self.chunk_data = {}
        self.encoding = encoding
        self.port = port
        self.parse_chunk()
        self.socket = socket(AF_INET, SOCK_DGRAM)

    def parse_chunk(self):
        file = open('chunk.json')
        data = json.load(file)
        for movie_id, contents in data.items():
            for timestamp in contents['chunks'][self.encoding]:
                (start_time, end_time) = parse_timestamp(timestamp)
                self.chunk_data.setdefault(movie_id, {})
                self.chunk_data[movie_id][start_time] = end_time

    def start_socket(self):
        print(f'{self.encoding} 소켓 시작. ({self.port})')
        self.socket.bind(('', self.port))
        while True:
            raw_data, sender_address = self.socket.recvfrom(1024)
            packet = Packet.parse(raw_data)
            print(f'{sender_address}에게서 패킷 수신. 내용: {packet}')
            self.handle_request(packet, sender_address)

    def handle_request(self, packet, sender_address):
        if packet['type'] == 'STREAM_REQUEST':
            if packet['encoding'] != self.encoding:
                print('존재하지 않는 인코딩을 요청함')
                reply_packet = Packet.make('STREAM_UNKNOWN', transaction_id=packet['transaction_id'])
                self.socket.sendto(reply_packet, sender_address)
                return
            if sender_address in self.session:  # 중복 패킷
                self.session[sender_address].set()
            stop_event = threading.Event()
            self.session[sender_address] = stop_event
            t = threading.Thread(
                target=self.stream_chunks,
                args=(packet, sender_address, stop_event),
                daemon=True
            )
            t.start()
        elif packet['type'] == 'STREAM_STOP':
            if sender_address in self.session:
                self.session[sender_address].set()
                del self.session[sender_address]

    def stream_chunks(self, packet, sender_address, stop_event):
        movie_id = str(packet['movie_id'])
        last_time = packet['tN']
        while True:
            if last_time not in self.chunk_data[movie_id]:
                print(f'{movie_id}: 완전히 전송 완료')
                send_packet = Packet.make(
                    'STREAM_END',
                    transaction_id=packet['transaction_id'],
                    movie_id=movie_id,
                    encoding=self.encoding
                )
                self.socket.sendto(send_packet, sender_address)
                break
            start_time = last_time
            end_time = self.chunk_data[movie_id][last_time]
            reply_packet = Packet.make(
                'STREAM_REPLY',
                transaction_id=packet['transaction_id'],
                movie_id=movie_id,
                encoding=self.encoding,
                chunk=f'<{start_time}, {end_time}>'
            )
            self.socket.sendto(reply_packet, sender_address)
            print('패킷 전송 완료')
            last_time = end_time

            chunk_delay = random.uniform(0.01, 10)

            if stop_event.wait(timeout=chunk_delay):
                break
        if sender_address in self.session and self.session[sender_address] == stop_event:
            del self.session[sender_address]


def parse_timestamp(timestamp):
    timestamp = timestamp[1:-1]
    start_time, end_time = timestamp.split(',')
    start_time = start_time.strip()
    end_time = end_time.strip()
    return start_time, end_time


def main():
    hq_server = StreamingServer('HQ', 61001)
    mq_server = StreamingServer('MQ', 61002)
    lq_server = StreamingServer('LQ', 61003)

    hq_thread = threading.Thread(target=hq_server.start_socket)
    mq_thread = threading.Thread(target=mq_server.start_socket)
    lq_thread = threading.Thread(target=lq_server.start_socket)

    hq_thread.start()
    mq_thread.start()
    lq_thread.start()

    print('스트리밍 서버가 실행되었습니다.')

    hq_thread.join()
    mq_thread.join()
    lq_thread.join()

    while True:
        user_input = input().strip().lower()
        if user_input == 'q':
            print('스트리밍 서버 종료')
            break


if __name__ == '__main__':
    main()
