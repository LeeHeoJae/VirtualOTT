import json
from socket import *

from utils.packet import Packet

# 목표: query를 받으면 manifest 파일 전송
# request: {
#     'type' : 'QUERY',
#     'transaction_id' : N
#     'index_url' : 'abCDN.net/CCCCCC'
# }
# response: {
#     'type': 'MANIFEST',
#     'transaction_id' : N
#     'index_url' : 'abCDN.net/CCCCCC'
#     'manifest' : {
#           "https://abCDN.net/HXHXHX": {
#                "movie_id": 8,
#                "HQ": {
#                   "ip":"127.0.0.1",
#                   "port"":60001
#                },
#                "MQ": 위와 같이,
#                "LQ": 위와 같이
#           }
#     }
# }
manifest = {}


def main():
    server_port = 60003
    server_socket = socket(AF_INET, SOCK_DGRAM)
    server_socket.bind(('', server_port))
    print('abCDN DNS Server 시작')
    file = open('utils/manifest.json')
    global manifest
    manifest = json.load(file)
    file.close()
    while True:
        request, ldns_address = server_socket.recvfrom(2048)
        json_message = Packet.parse(request)
        print(f'LDNS에게 받은 내용: {json_message}')
        # query 단 하나
        if json_message['type'] == 'QUERY':
            print('7. LDNS에게 영상에 해당하는 Manifest 파일을 전송한다.')
            send_response_ldns(server_socket, json_message['index_url'], json_message['transaction_id'], ldns_address)


def send_response_ldns(server_socket, address, transaction_id, ldns_address):
    data = {
        'index_url': address,
        'manifest': manifest[address]
    }
    server_socket.sendto(Packet.make('MANIFEST', transaction_id=transaction_id, **data), ldns_address)


if __name__ == '__main__':
    main()
