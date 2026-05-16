from socket import *
import json

from packet import Packet

server_port = 60001
server_socket = socket(AF_INET, SOCK_DGRAM)
server_socket.bind(('', server_port))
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
    client_request, client_address = server_socket.recvfrom(2048)
    json_message = Packet.parse(client_request)
    if json_message['type'] == "GET_INDEX":
        response = {
            'type': "RESPONSE_INDEX",
            'data': f'https://index.netplus.com/{index[json_message['data']]}'
        }
        server_socket.sendto(json.dumps(response).encode(), client_address)
