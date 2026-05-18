from socket import *
from packet import Packet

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
    'index.netplus.com/AAAAAA': 'abCDN.net/AXAXAX',
    'index.netplus.com/BBBBBB': 'abCDN.net/BXBXBX',
    'index.netplus.com/CCCCCC': 'abCDN.net/CXCXCX',
    'index.netplus.com/DDDDDD': 'abCDN.net/DXDXDX',
    'index.netplus.com/EEEEEE': 'abCDN.net/EXEXEX',
    'index.netplus.com/FFFFFF': 'abCDN.net/FXFXFX',
    'index.netplus.com/GGGGGG': 'abCDN.net/GXGXGX',
    'index.netplus.com/HHHHHH': 'abCDN.net/HXHXHX',
    'index.netplus.com/IIIIII': 'abCDN.net/IXIXIX',
}


def main():
    server_port = 60002
    server_socket = socket(AF_INET, SOCK_DGRAM)
    server_socket.bind(('', server_port))
    print('Net+ DNS Server 시작')

    while True:
        request, (ldns_ip, ldns_port) = server_socket.recvfrom(2048)
        json_message = Packet.parse(request)
        # query 단 하나
        if json_message['type'] == 'QUERY':
            print('LDNS에게서 Query')
            send_response_ldns(server_socket, json_message['index_url'], json_message['transaction_id'],
                               (ldns_ip, ldns_port))


def send_response_ldns(server_socket, target_address, transaction_id, request_address):
    print(f'LDNS에게 Response')
    # target_address: index.netplus.com/CCCCCC
    # -> abCDN.net/CXCXCX
    data = {
        'index_url': dictionary[target_address]
    }
    server_socket.sendto(Packet.make('RESPONSE', transaction_id=transaction_id, **data),
                         request_address)


if __name__ == '__main__':
    main()
