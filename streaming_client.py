import queue
import threading
from collections import deque
from socket import *

from packet import Packet


class StreamingClient(object):
    def __init__(self, client_socket: socket, manifest, buffer_max_size=20, buffer_minimal_size=5, k=3, alpha=0.5,
                 beta=0.6, gamma=0.3):
        self.socket = client_socket
        self.movie_id = str(manifest['movie_id'])
        self.manifest = manifest
        self.encoding = 'HQ'  # 시작은 HQ
        self.last_encoding = None
        self.address = self.get_address()
        self.current_time = 0  # 현재 플레이중인 시간
        self.buffered_time = 0  # 버퍼된 마지막 청크의 시간
        self.transition_time = None  # 새 청크가 들어왔을 때 어디부터 시작할지..
        self.tN = 0
        self.stop_event = threading.Event()

        self.BUFFER_MAX_SIZE = buffer_max_size  # 버퍼에 들어갈 수 있는 최대 청크 양
        self.BUFFER_MINIMAL_SIZE = buffer_minimal_size  # 버퍼에 들어가 있어야 하는 최소 양
        self.buffer = queue.Queue(maxsize=self.BUFFER_MAX_SIZE)
        self.current_chunk: dict = None
        self.is_paused = False
        self.is_eof = False
        self.is_overflowed = False

        self.r_buffer = 0
        self.k = k
        self.alpha = alpha
        self.beta = beta
        self.gamma = gamma
        self.probe_history = deque(maxlen=self.k)
        self.encoding_cooltime = 3000  # 인코딩 변경하고 바로 바뀌지 않도록
        self.probe_cooltime = 4000

    def start_streaming(self):
        print('스트리밍을 시작합니다.')
        self.send_stream_request()
        # 필요한 스레드
        # 1. 서버에서 패킷 받아오기
        # 2. 재생 프로그램
        # 3. buffer를 통해 인코딩 변경
        threading.Thread(target=self.receive_packet, daemon=True).start()
        threading.Thread(target=self.player, args=(self.stop_event,), daemon=True).start()
        # threading.Thread(target=self.prober, daemon=True).start()

    def send_stream_request(self, is_changed_encoding=True):
        if is_changed_encoding:  # 인코딩 변경은 현재 청크의 tN으로
            if self.current_chunk is None:
                last_time = format_time(0)
            else:
                last_time = format_time(self.current_chunk['end_time'])
        else:  # 영상 재개는 buffered chunk의 마지막 시간
            last_time = format_time(self.buffered_time)
        request_packet = Packet.make(
            'STREAM_REQUEST',
            movie_id=self.movie_id,
            encoding=self.encoding,
            tN=last_time,
        )
        self.socket.sendto(request_packet, self.address)

    def send_stream_stop(self):
        stop_packet = Packet.make('STREAM_STOP', movie_id=self.movie_id, encoding=self.encoding)
        self.socket.sendto(stop_packet, self.address)

    # 인코딩을 바꿀 때 필수로 사용
    def get_address(self):
        address = self.manifest[self.encoding]
        return address['ip'], int(address['port'])

    def receive_packet(self):
        try:
            while True:
                raw_data, sender_address = self.socket.recvfrom(1024)
                packet = Packet.parse(raw_data)
                print(f'전달받은 패킷 내용: {packet}')
                if packet['type'] == 'STREAM_REPLY':
                    if self.movie_id != str(packet['movie_id']):
                        continue
                    if self.encoding != packet['encoding']:
                        continue

                    start_time, end_time = parse_timestamp(packet['chunk'])
                    if end_time <= self.current_time:
                        continue
                    if self.buffer.full():
                        print(f'버퍼 오버플로우 발생. 잠시 스트리밍 중지: {self.buffer.qsize()}')
                        # TODO: 잠깐 중지했다가 다시 요청
                        self.send_stream_stop()
                        self.is_overflowed = True
                        continue
                    if self.last_encoding is not None and self.last_encoding != self.encoding:
                        if self.current_chunk['end_time'] <= start_time:  # i) 새 청크가 일찍 옴
                            while not self.buffer.empty():  # 버퍼 초기화
                                self.buffer.get()
                            self.buffered_time = end_time
                            self.buffer.put({
                                'start_time': start_time,
                                'end_time': end_time,
                            })
                            self.last_encoding = self.encoding
                        else:  # ii) 새 청크가 늦게 옴
                            continue
                        continue

                    if self.buffered_time == start_time:
                        print(f'정상 패킷 수신: {packet["chunk"]}')
                        self.buffered_time = end_time
                        self.buffer.put({
                            'start_time': start_time,
                            'end_time': end_time,
                        })
                        self.last_encoding = self.encoding
                    elif self.buffered_time > start_time:
                        print(
                            f'이미 버퍼된 chunk를 수신 buffered:{format_time(self.buffered_time)}, 수신한 청크: {packet["chunk"]}')
                    elif self.buffered_time < start_time:
                        print(f'패킷 유실을 감지했습니다: {packet["chunk"]}')
                elif packet['type'] == 'STREAM_END' and packet['encoding'] == self.encoding:
                    self.is_eof = True

        except Exception as e:
            print(f'receive_packet 에러 발생: {e}')

    # 중지, 재생, encoding 변경
    def player(self, stop_event):
        try:
            # 초기 버퍼링
            print(f'버퍼가 찰 때까지 버퍼링합니다. ~ {self.BUFFER_MINIMAL_SIZE}')
            while self.buffer.qsize() < self.BUFFER_MINIMAL_SIZE and not stop_event.is_set():
                if self.is_eof:
                    break
                if stop_event.wait(timeout=0.2):
                    return
            print('영상 재생 시작')
            while not stop_event.is_set():
                if self.buffer.qsize() == 0 or self.is_paused:
                    if self.buffer.qsize() == 0 and self.is_eof:
                        print('영상이 종료되었습니다.')
                        stop_event.set()
                        break
                    if self.is_paused:
                        print(f'퍼즈되었습니다. 재생지점: {format_time(self.current_time)}')
                        self.send_stream_stop()
                    else:
                        print('버퍼가 비었습니다. 대기를 시작합니다.')
                    # 퍼즈하거나 버퍼 최소사이즈를 충족하지 못하면 무한 대기
                    while ((self.is_paused or self.buffer.qsize() < self.BUFFER_MINIMAL_SIZE)
                           and not stop_event.is_set()):
                        if stop_event.wait(timeout=0.1):
                            return
                    if not stop_event.is_set():
                        print(f'영상을 다시 재개합니다. 재생시점: {format_time(self.current_time)}')
                        if self.buffer.qsize() < self.BUFFER_MAX_SIZE:
                            self.send_stream_request(is_changed_encoding=False)
                        continue
                if self.current_chunk is None or self.current_chunk['end_time'] <= self.current_time:  # 살짝 삐끗할 수도
                    print(f'버퍼 하나 소모. 현재 버퍼 개수: {self.buffer.qsize()}. 시청 지점: {format_time(self.current_time)}')
                    self.current_chunk = self.buffer.get()
                if self.is_overflowed:
                    if self.buffer.qsize() <= (self.BUFFER_MAX_SIZE // 4 * 3):
                        print(f'버퍼에 여유가 생겼습니다. 스트리밍 재개: {self.buffer.qsize()}')
                        self.is_overflowed= False
                        self.send_stream_request(is_changed_encoding=False)
                self.current_time += 10
                if not self.is_eof:
                    if self.encoding_cooltime > 0:
                        self.encoding_cooltime -= 10
                    if self.probe_cooltime > 0:
                        self.probe_cooltime -= 10
                    if self.current_time % 2000 == 0:
                        self.select_adaptive_encoding()
                    if self.current_time % 1000 == 0 and self.probe_cooltime <= 0:
                        self.probe()
                if stop_event.wait(timeout=0.01):  # 10ms마다 buffer 사용
                    break
        except Exception as e:
            print(f'player 에러 발생: {e}')

    def select_adaptive_encoding(self):
        if self.encoding_cooltime > 0:
            return
        if len(self.probe_history) < self.k:
            return
        if self.beta > self.r_buffer >= self.gamma:  # 보통 부하
            return
        original_encoding = self.encoding
        if self.r_buffer >= self.beta:  # 저부하
            self.upgrade_encoding()
        else:  # 고부하
            self.downgrade_encoding()
        self.encoding_cooltime = 6000
        self.probe_cooltime = 4000
        if original_encoding == self.encoding:
            return

        self.last_encoding = original_encoding
        self.send_stream_stop()
        self.tN = self.current_chunk['end_time'] if self.current_chunk else 0
        self.address = self.get_address()  # 주소 업데이트
        self.send_stream_request(is_changed_encoding=True)

    def upgrade_encoding(self):
        if self.encoding == 'HQ':
            return
        elif self.encoding == 'MQ':
            self.encoding = 'HQ'
        else:
            self.encoding = 'MQ'
        print(f'인코딩을 업그레이드합니다. {self.last_encoding} -> {self.encoding}. R_buffer: {self.r_buffer}')

    def downgrade_encoding(self):
        if self.encoding == 'LQ':
            return
        elif self.encoding == 'HQ':
            self.encoding = 'MQ'
        else:
            self.encoding = 'LQ'
        print(f'인코딩을 다운그레이드합니다. {self.last_encoding} -> {self.encoding}. R_buffer: {self.r_buffer}')

    def calculate_r_buffer(self):
        if not self.probe_history:
            return self.r_buffer
        something = sum(self.probe_history) / len(self.probe_history)
        result = self.alpha * self.r_buffer + (1 - self.alpha) * something
        self.r_buffer = result
        return result

    def probe(self):
        result = self.buffer.qsize() / self.BUFFER_MAX_SIZE
        self.probe_history.append(result)
        if len(self.probe_history) >= self.k:
            self.calculate_r_buffer()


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
