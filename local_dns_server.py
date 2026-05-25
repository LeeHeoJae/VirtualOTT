from socket import *

from config_manager import ConfigManager
from packet import Packet


# 목표: client 에게 query를 받으면 dns 서버들에게 query를 보내서 최종적으로 manifest 파일을 client에게 보내는 것
# request: { from Client
#     'type' : 'QUERY',
#     'transaction_id' : N
#     'index_url' : 'index.netplus.com/CCCCCC'
# } -> response: { Client에게서 query가 들어왔으니 Net+ DNS 서버에게 query
#     'type' : 'QUERY',
#     'transaction_id' : N
#     'index_url' : 'index.netplus.com/CCCCCC'
# }
# or { from Net+ DNS Server
#     'type' : 'RESPONSE',
#     'transaction_id' : N
#     'index_url' : 'abCDN.net/CXCXCX'
# } -> response: { Net+ DNS 서버에게 abCDN DNS 서버 주소를 받았으니 abCDN DNS 서버에게 query
#     'type' : 'QUERY',
#     'transaction_id' : N
#     'index_url' : ''abCDN.net/CXCXCX'
# }
# or { from abCDN DNS Server
#     'type' : 'MANIFEST',
#     'transaction_id' : N
#     'index_url' : 'abCDN.net/CXCXCX'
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
# } -> response: { manifest 받았으니 client에게 전달
#     'type' : 'MANIFEST',
#     'index_url' : 'abCDN.net/CXCXCX'
#     'manifest' : {
#           "https://abCDN.net/HXHXHX": {
#                "movie_id": 8,
#                위와 같이
#           }
#     }
# }

def main():
    server_port = 60000
    server_socket = socket(AF_INET, SOCK_DGRAM)
    server_socket.bind(('', server_port))
    print('Local DNS Server 시작')
    # 누가 보낸 패킷이었는지와 아이피, 포트를 기억하기 위한 변수
    client_map = {}
    while True:
        request, (sender_ip, sender_port) = server_socket.recvfrom(2048)
        json_message = Packet.parse(request)
        print(f'전송받은 내용: {json_message}')
        transaction_id = json_message['transaction_id']
        # query, response, manifest 세 가지 중 하나
        if json_message['type'] == 'QUERY':
            client_map[transaction_id] = (sender_ip, sender_port)
            print('4. Net+ DNS 서버에게 Query를 보낸다.')
            ask_dns(server_socket, 'NET', transaction_id, json_message['index_url'])
        elif json_message['type'] == 'RESPONSE':
            print('6. abCDN DNS 서버에게 Query를 보낸다.')
            ask_dns(server_socket, 'CDN', transaction_id, json_message['index_url'])
        elif json_message['type'] == 'MANIFEST':
            print('8. Client에게 Manifest 파일을 전송한다.')
            send_response_client(server_socket, client_map[transaction_id], json_message)
            if transaction_id in client_map:
                del client_map[transaction_id]


def ask_dns(server_socket, target_dns, transaction_id, target_address):
    print(f'{target_dns} DNS 서버에게 Query 요청')
    if target_dns == 'NET':
        (dns_ip, dns_port) = ConfigManager().get_address('netplus_dns_server')
    else:  # CDN
        (dns_ip, dns_port) = ConfigManager().get_address('abCDN_dns_server')
    request_packet = Packet.make('QUERY', transaction_id=transaction_id, index_url=target_address)
    server_socket.sendto(request_packet, (dns_ip, dns_port))


def send_response_client(server_socket, client, json_message):
    (client_ip, client_port) = client
    request_packet = Packet.make('MANIFEST', index_url=json_message['index_url'], manifest=json_message['manifest'])
    server_socket.sendto(request_packet, (client_ip, client_port))


if __name__ == '__main__':
    main()
