import json
import random
import threading
from socket import *

from packet import Packet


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
# }
# { 동영상을 완전히 전송했을 때 전송
#     'type' : 'STREAM_END',
#     'transaction_id' : N,
#     'movie_id' : 1,
#     'encoding' : 'HQ'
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
                self.chunk_data.setdefault(movie_id, [])
                self.chunk_data[movie_id].append((start_time, end_time))
            self.chunk_data[movie_id].sort(key=lambda x: x[0])

    def start_socket(self):
        print(f'{self.encoding} 소켓 시작. ({self.port})')
        self.socket.bind(('', self.port))
        while True:
            # TODO: 클라이언트가 팅겨서 꺼져버리면 에러가 뜸
            raw_data, sender_address = self.socket.recvfrom(1024)
            packet = Packet.parse(raw_data)
            print(f'{self.encoding}서버 {sender_address}에게서 패킷 수신. 내용: {packet}')
            self.handle_request(packet, sender_address)

    def handle_request(self, packet, sender_address):
        if packet['type'] == 'STREAM_REQUEST':
            if packet['encoding'] != self.encoding:
                print(f'{self.encoding}서버 존재하지 않는 인코딩을 요청함')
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
        last_time = deformat_time(packet['tN'])
        while True:
            start_time, end_time = self.search_chunk(movie_id, last_time)
            if start_time is None:  # 청크가 존재하지 않음
                print(f'{self.encoding}서버 {movie_id}: 완전히 전송 완료')
                send_packet = Packet.make(
                    'STREAM_END',
                    transaction_id=packet['transaction_id'],
                    movie_id=movie_id,
                    encoding=self.encoding
                )
                self.socket.sendto(send_packet, sender_address)
                break
            reply_packet = Packet.make(
                'STREAM_REPLY',
                movie_id=movie_id,
                encoding=self.encoding,
                chunk=f'<{format_time(start_time)}, {format_time(end_time)}>'
            )
            self.socket.sendto(reply_packet, sender_address)
            print(f'{self.encoding}서버 패킷 전송 완료: <{format_time(start_time)}, {format_time(end_time)}>')
            last_time = end_time

            #chunk_delay = random.uniform(0.2, 5)

            # HQ가 되면 버퍼가 덜 쌓이도록, LQ가 되면 버퍼가 더 쌓이도록 조작
            if self.encoding == 'HQ':
                chunk_delay = random.uniform(0.8, 3)
            elif self.encoding == 'MQ':
                chunk_delay = random.uniform(0.4, 1.5)
            else:
                chunk_delay = random.uniform(0.2, 1)
            if stop_event.wait(timeout=chunk_delay):
                break
        if sender_address in self.session and self.session[sender_address] == stop_event:
            del self.session[sender_address]

    def search_chunk(self, movie_id, searching_time):
        chunks = self.chunk_data.get(movie_id, [])
        if not chunks:
            return None, None
        left = 0
        right = len(chunks) - 1

        while left <= right:
            mid = (left + right) // 2
            start_time, end_time = chunks[mid]
            if start_time == searching_time:
                return start_time, end_time
            elif start_time < searching_time < end_time:
                if mid + 1 < len(chunks):
                    return chunks[mid+1]
                else:
                    return None, None
            elif searching_time < start_time:
                right = mid - 1
            else:
                left = mid + 1
                
        return None, None


# ms -> <xx:yy:zz:abc>
def format_time(ms):
    seconds = ms // 1000
    minutes = seconds // 60
    hours = minutes // 60

    ms_part = ms % 1000
    sec_part = seconds % 60
    min_part = minutes % 60

    return f"{hours:02d}:{min_part:02d}:{sec_part:02d}:{ms_part:03d}"


# <xx:yy:zz:abc, xx:yy:zz:abc> -> ms, ms
def parse_timestamp(timestamp):
    timestamp = timestamp[1:-1]

    start_time, end_time = timestamp.split(',')
    start_time = start_time.strip()
    end_time = end_time.strip()

    return deformat_time(start_time), deformat_time(end_time)


# xx:yy:zz:abc -> ms
def deformat_time(timestamp):
    hour, minute, second, ms = timestamp.split(':')
    result = int(ms)
    result += 1000 * int(second)
    result += 60 * 1000 * int(minute)
    result += 60 * 60 * 1000 * int(hour)
    return result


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


if __name__ == '__main__':
    main()
