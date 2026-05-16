from socket import *
from packet import Packet

# 목표: query를 받으면 abCDN DNS 서버 주소를 response
# request: {
#     'type' : 'QUERY',
#     'data' : 'abCDN.net'
# }
# response: {
#     'type': 'RESPONSE',
#     'ip' : '127.0.0.1'
#     'port' : '60003'
# }


def main():
    serverPort = 60002
    serverSocket = socket(AF_INET, SOCK_DGRAM)
    serverSocket.bind(('', serverPort))
    print('Net+ dns server 시작')
    while True:
        request, (ldnsAddress, ldnsPort) = serverSocket.recvfrom(2048)
        jsonMessage = Packet.parse(request)
        # query 단 하나
        if jsonMessage['type'] == 'QUERY':
            print('LDNS에게 response')
            sendResponse2LDNS(serverSocket, jsonMessage['data'], ldnsPort)



def sendResponse2LDNS(serverSocket, address, ldnsPort):
    # TODO: config.txt에서 address에 해당하는 아이피와 포트 불러오기
    data = {
        'ip': '127.0.0.1',
        'port': '60003'
    }
    serverSocket.sendto(Packet.make('RESPONSE', **data), ('127.0.0.1', ldnsPort))

if __name__ == '__main__':
    main()
