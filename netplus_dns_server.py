from socket import *
from utils.packet import Packet

# 목표: query를 받으면 abCDN DNS 서버 주소를 response
# request: {
#     'type' : 'QUERY',
#     'transaction_id' : N
#     'index_url' : 'index.netplus.com/CCCCCC'
# }
# response: {
#     'type': 'RESPONSE',
#     'transaction_id' : N
#     'index_url' : 'abCDN.net/CXCXCX'
# }
dictionary = {
    'https://index.netplus.com/AAAAAA': 'https://abCDN.net/AXAXAX',
    'https://index.netplus.com/BBBBBB': 'https://abCDN.net/BXBXBX',
    'https://index.netplus.com/CCCCCC': 'https://abCDN.net/CXCXCX',
    'https://index.netplus.com/DDDDDD': 'https://abCDN.net/DXDXDX',
    'https://index.netplus.com/EEEEEE': 'https://abCDN.net/EXEXEX',
    'https://index.netplus.com/FFFFFF': 'https://abCDN.net/FXFXFX',
    'https://index.netplus.com/GGGGGG': 'https://abCDN.net/GXGXGX',
    'https://index.netplus.com/HHHHHH': 'https://abCDN.net/HXHXHX',
    'https://index.netplus.com/IIIIII': 'https://abCDN.net/IXIXIX',
}


def main():
    server_port = 60002
    server_socket = socket(AF_INET, SOCK_DGRAM)
    server_socket.bind(('', server_port))
    print('Net+ DNS Server 시작')

    while True:
        request, (ldns_ip, ldns_port) = server_socket.recvfrom(2048)
        json_message = Packet.parse(request)
        print(f'LDNS에게 받은 내용: {json_message}')
        # query 단 하나
        if json_message['type'] == 'QUERY':
            print('5. LDNS 서버에게 영상에 해당하는 abCDN DNS 서버 주소를 보낸다.')
            send_response_ldns(server_socket, json_message['index_url'], json_message['transaction_id'],
                               (ldns_ip, ldns_port))


def send_response_ldns(server_socket, target_address, transaction_id, request_address):
    # target_address: index.netplus.com/CCCCCC
    # -> abCDN.net/CXCXCX
    data = {
        'index_url': dictionary[target_address]
    }
    server_socket.sendto(Packet.make('RESPONSE', transaction_id=transaction_id, **data),
                         request_address)


if __name__ == '__main__':
    main()
