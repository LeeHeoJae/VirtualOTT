from socket import *
from packet import Packet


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
#     TODO
# }


def main():
    server_port = 60003
    server_socket = socket(AF_INET, SOCK_DGRAM)
    server_socket.bind(('', server_port))
    print('abCDN DNS Server 시작')
    while True:
        request, (ldns_address, ldns_port) = server_socket.recvfrom(2048)
        json_message = Packet.parse(request)
        # query 단 하나
        if json_message['type'] == 'QUERY':
            print('LDNS에게서 Query')
            send_response_ldns(server_socket, json_message['index_url'], json_message['transaction_id'], ldns_port)


def send_response_ldns(server_socket, address, transaction_id, ldns_port):
    print(f'LDNS에게 Response')
    # TODO: config.txt에서 address에 해당하는 아이피와 포트 불러오기
    data = {
        'index_url' : address,
        # TODO: Manifest
    }
    server_socket.sendto(Packet.make('MANIFEST', transaction_id=transaction_id, **data), ('127.0.0.1', ldns_port))


if __name__ == '__main__':
    main()
