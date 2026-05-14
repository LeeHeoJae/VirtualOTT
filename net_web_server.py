from socket import *
import json

from packet import Packet

serverPort = 60001
serverSocket = socket(AF_INET, SOCK_DGRAM)
serverSocket.bind(('', serverPort))
print('net+ web server 시작')
index = {
    '1': 'AAAAAA',
    '2': 'BBBBBB',
    '3': 'CCCCCC',
    '4': 'DDDDDD',
    '5': 'EEEEEEE',
    '6': 'FFFFFFF',
    '7': 'GGGGGGG',
    '8': 'HHHHH',
    '9': 'JJJJJJ',
}
while True:
    clientRequest, clientAddress = serverSocket.recvfrom(2048)
    jsonMessage = Packet.parse(clientRequest)
    if jsonMessage['type'] == "GET_INDEX":
        response = {
            'type': "RESPONSE_INDEX",
            'data': f'https://index.netplus.com/{index[jsonMessage['data']]}'
        }
        serverSocket.sendto(json.dumps(response).encode(), clientAddress)
