import queue
import threading
from socket import *

from utils.packet import Packet


class StreamingClient(object):
    def __init__(self, client_socket: socket, manifest):
        self.socket = client_socket
        self.movie_id = manifest['movie_id']
        self.manifest = manifest
        self.address = self.update_address()
        self.current_time = 0  # 현재 플레이중인 시간
        self.buffered_time = 0  # 버퍼 완료 시간. (실제로 버퍼된 양: buffered_time-current_time)
        self.encoding = 'HQ'  # 시작은 HQ
        self.tN = 0
        self.is_playing = False

    def start_streaming(self):
        print('스트리밍을 시작합니다.')
        self.send_stream_request('HQ', '00:00:00:000')
        # 필요한 스레드
        # 1. 서버에서 패킷 받아오기
        # 2. 재생 프로그램
        # 3. buffer를 통해 인코딩 변경
        threading.Thread(target=self.receive_packet, daemon=True).start()
        threading.Thread(target=self.player, daemon=True).start()
        threading.Thread(target=self.prober, daemon=True).start()

    def send_stream_request(self, encoding, tN):
        request_packet = Packet.make(
            'STREAM_START',
            movie_id=self.movie_id,
            encoding=self.encoding,
            tN=format_time(self.tN),
        )

    def send_stream_stop(self):
        stop_packet = Packet.make('STREAM_STOP', movie_id=self.movie_id, encoding=self.encoding)
        self.socket.sendto(stop_packet, self.address)

    # 인코딩을 바꿀 때 필수로 사용
    def update_address(self):
        address = self.manifest[self.encoding]
        return address['ip'], address['port']

    def receive_packet(self):
        while True:
            raw_data, sender_address = self.socket.recvfrom(1024)
            packet = Packet.parse(raw_data)
            print(f'전달받은 패킷 내용: {packet}')
            if packet['type'] == 'STREAM_REPLY':
                if self.movie_id == packet['movie_id']:
                    if self.encoding == packet['encoding']:
                        start_time, end_time = parse_timestamp(packet['chunk'])
                        if self.buffered_time == start_time:
                            print(f'정상 패킷 수신: {packet['chunk']}')
                            self.buffered_time = end_time
                        elif self.buffered_time > start_time:
                            print(f'이미 버퍼된 chunk를 수신 buffered:{self.buffered_time}, 수신한 청크: {packet["chunk"]}')
                        elif self.buffered_time < start_time:
                            print(f'패킷 유실을 감지했습니다: {packet["chunk"]}')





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
