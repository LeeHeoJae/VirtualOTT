import queue
import threading
import time
from collections import deque
from socket import *
from format import format_time, parse_timestamp

from packet import Packet


class StreamingClient(object):
    def __init__(self, client_socket: socket, manifest, buffer_max_size=7, buffer_minimal_size=3, k=4, alpha=0.2,
                 beta=0.7, gamma=0.3):
        self.socket = client_socket
        self.movie_id = str(manifest['movie_id'])
        self.manifest = manifest
        self.encoding = 'HQ'  # 시작은 HQ
        self.last_encoding = None
        self.address = self.get_address()
        self.current_time = 0  # 현재 플레이중인 시간
        self.buffered_time = 0  # 버퍼된 마지막 청크의 시간
        self.tN = 0
        self.stop_event = threading.Event()

        self.BUFFER_MAX_SIZE = buffer_max_size  # 버퍼에 들어갈 수 있는 최대 청크 양
        self.BUFFER_MINIMAL_SIZE = buffer_minimal_size  # 버퍼에 들어가 있어야 하는 최소 양
        self.buffer = queue.Queue(maxsize=self.BUFFER_MAX_SIZE)
        self.current_chunk: dict = None
        self.is_paused = False
        self.is_eof = False
        self.is_overflowed = False
        self.is_double_speed = False
        self.is_blackout = False

        self.r_buffer = 0
        self.k = k
        self.alpha = alpha
        self.beta = beta
        self.gamma = gamma
        self.probe_history = deque(maxlen=self.k)
        self.encoding_cooltime = 2.5 * buffer_minimal_size * 1000  # 버퍼에 찬 값은 다 사용한 후에 체크하도록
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
        encoding = self.last_encoding if self.last_encoding else self.encoding
        stop_packet = Packet.make('STREAM_STOP', movie_id=self.movie_id, encoding=encoding)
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
                    if end_time <= self.current_time:  # 이미 지난 청크
                        continue

                    if self.last_encoding is not None and self.last_encoding != self.encoding:  # 인코딩이 변경되었을 때
                        current_end_time = self.current_chunk['end_time'] if self.current_chunk else 0
                        if current_end_time <= start_time:  # i) 새 청크가 일찍 옴 or ii) 드디어 조건을 만족하는 청크가 도착
                            while not self.buffer.empty():  # 버퍼 초기화
                                self.buffer.get()
                            self.buffered_time = end_time
                            self.buffer.put({
                                'start_time': start_time,
                                'end_time': end_time,
                            })
                            self.last_encoding = self.encoding
                            print(f'정상 패킷 수신(화질전환): {packet["chunk"]}')
                        else:  # ii) 새 청크가 늦게 옴
                            continue
                        continue
                    if self.buffer.full():  # 오버플로우 발생
                        print(f'버퍼 오버플로우 발생. 잠시 스트리밍 중지: {self.buffer.qsize()}')
                        self.send_stream_stop()
                        self.is_overflowed = True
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
                    self.is_blackout = False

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
                is_end_chunk = self.current_chunk is None or self.current_chunk['end_time'] <= self.current_time
                if (is_end_chunk and self.buffer.qsize() == 0) or self.is_paused:
                    if is_end_chunk and self.buffer.qsize() == 0 and self.is_eof:
                        print('영상이 종료되었습니다.')
                        stop_event.set()
                        break
                    if self.is_paused:
                        print(f'퍼즈되었습니다. 재생지점: {format_time(self.current_time)}')
                        self.send_stream_stop()
                    else:
                        if self.last_encoding != self.encoding:
                            print(f'새 인코딩({self.encoding}) 청크의 지연으로 블랙아웃 발생. 대기를 시작합니다.')
                            self.is_blackout = True
                        else:
                            print('버퍼가 비었습니다. 대기를 시작합니다.')
                    # 퍼즈하거나 버퍼가 없으면 무한 대기
                    while ((self.is_paused or self.buffer.qsize() == 0)
                           and not stop_event.is_set()):
                        if not self.is_paused and not self.is_eof:
                            # 버퍼링 중에도 필요하면 인코딩이 변경되도록
                            self.probe_cooltime -= 100
                            self.encoding_cooltime -= 100
                            if self.probe_cooltime <= 0:
                                self.probe()
                                self.probe_cooltime = 1000
                            if self.encoding_cooltime <= 0:
                                self.select_adaptive_encoding()
                                self.encoding_cooltime = 10000
                        if stop_event.wait(timeout=0.1):
                            return
                    if not stop_event.is_set():
                        self.is_blackout = False
                        print(f'영상을 다시 재개합니다. 재생시점: {format_time(self.current_time)}')
                        if self.buffer.qsize() < self.BUFFER_MAX_SIZE:
                            self.send_stream_request(is_changed_encoding=False)
                        continue
                if self.current_chunk is None or self.current_chunk['end_time'] <= self.current_time:  # 살짝 삐끗할 수도
                    self.current_chunk = self.buffer.get()
                    print(f'버퍼 하나 소모. 현재 버퍼 개수: {self.buffer.qsize()}. 시청 지점: {format_time(self.current_time)}')
                if self.is_overflowed:
                    if self.buffer.qsize() <= int(self.BUFFER_MAX_SIZE / 4 * 3):
                        print(f'버퍼에 여유가 생겼습니다. 스트리밍 재개: {self.buffer.qsize()}')
                        self.is_overflowed = False
                        self.send_stream_request(is_changed_encoding=False)
                if self.is_double_speed:
                    if self.current_time + 10 == self.buffered_time:
                        self.current_time += 10
                    else:
                        self.current_time += 20
                else:
                    self.current_time += 10

                if not self.is_eof:
                    self.encoding_cooltime -= 10
                    self.probe_cooltime -= 10
                    if self.encoding_cooltime <= 0:
                        self.select_adaptive_encoding()
                        self.encoding_cooltime = 10000
                    if self.probe_cooltime <= 0:
                        self.probe()
                        self.probe_cooltime = 2000
                if stop_event.wait(timeout=0.01):  # 10ms마다 buffer 사용
                    break
        except Exception as e:
            print(f'player 에러 발생: {e}')

    def select_adaptive_encoding(self):
        if len(self.probe_history) < self.k:
            return
        if self.beta > self.r_buffer >= self.gamma:  # 보통 부하
            return
        original_encoding = self.encoding
        if self.r_buffer >= self.beta:  # 저부하
            self.upgrade_encoding()
        else:  # 고부하
            self.downgrade_encoding()
        if original_encoding == self.encoding:
            return
        self.apply_network_encoding_change(original_encoding)

    def upgrade_encoding(self):
        if self.encoding == 'HQ':
            return
        elif self.encoding == 'MQ':
            self.encoding = 'HQ'
        else:
            self.encoding = 'MQ'
        print(f'인코딩을 업그레이드합니다. {self.last_encoding} -> {self.encoding}. (k={self.k}, beta={self.beta}, gamma={self.gamma}) R_buffer: {self.r_buffer}')

    def downgrade_encoding(self):
        if self.encoding == 'LQ':
            return
        elif self.encoding == 'HQ':
            self.encoding = 'MQ'
        else:
            self.encoding = 'LQ'
        print(f'인코딩을 다운그레이드합니다. {self.last_encoding} -> {self.encoding}. (k={self.k}, beta={self.beta}, gamma={self.gamma}) R_buffer: {self.r_buffer}')

    def manual_upgrade(self, enforce_blackout = False):
        original_encoding = self.encoding
        self.upgrade_encoding()
        if original_encoding != self.encoding:
            self.apply_network_encoding_change(original_encoding, enforce_blackout)

    def manual_downgrade(self):
        original_encoding = self.encoding
        self.downgrade_encoding()
        if original_encoding != self.encoding:
            self.apply_network_encoding_change(original_encoding)

    def apply_network_encoding_change(self, original_encoding, enforce_blackout = False):
        self.encoding_cooltime = 10000
        self.probe_history.clear()
        self.last_encoding = original_encoding
        self.send_stream_stop()
        self.tN = self.current_chunk['end_time'] if self.current_chunk else 0
        self.address = self.get_address()
        if enforce_blackout:
            print('패킷 송신을 지연시켜 블랙아웃 재현')
            def delayed_request():
                time.sleep(10)
                self.send_stream_request(is_changed_encoding=True)
            threading.Thread(target=delayed_request, daemon=True).start()
        else:
            self.send_stream_request(is_changed_encoding=True)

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
