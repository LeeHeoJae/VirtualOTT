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
#     'chunk' : ['<xx:yy:zz:abc, xx:yy:zz:abc>', '<xx:yy:zz:abc, xx:yy:zz:abc>']
# }


class StreamingServer:
    def __init__(self, role, port):
        self.role = role
        self.port = port
        self.parse_chunk()
        self.socket = socket(AF_INET, SOCK_DGRAM)

    def parse_chunk(self):
        # TODO: role에 해당하는 chunk 파일 읽어놓기
        None

    def start_socket(self):
        print(f'{self.role} 소켓 시작. ({self.port})')
        self.socket.bind(('', self.port))
        while True:
            raw_data, sender_address = self.socket.recvfrom(1024)
            packet = Packet.parse(raw_data)
            print(f'{sender_address}에게서 패킷 수신. 내용: {packet}')
            self.handle_request(packet, sender_address)

    def handle_request(self, packet, sender_address):
        if packet['type']=='STREAM_REQUEST':
            if not self.has_encoding():
                print('존재하지 않는 인코딩을 요청함')
                reply_packet = Packet.make('STREAM_UNKNOWN', transaction_id=packet['transaction_id'])
                self.socket.sendto(reply_packet, sender_address)
                return
            last_time = packet['tN'] #현재 재생중인 청크의 마지막 time




    def has_encoding(self):
        # TODO: 존재하지 않는 인코딩을 찾아왔을 수도 있음
        None