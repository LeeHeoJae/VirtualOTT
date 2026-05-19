from socket import *
from utils.packet import Packet

# request: { from Client
#     'type' : 'GET_INDEX',
#     'movie_id' : '3'
# } -> response: { Client에게서 query가 들어왔으니 Net+ DNS 서버에게 query
#     'type' : 'RESPONSE_INDEX',
#     'movie_id' : '3'
#     'index_url' : 'https://index.netplus.com/CCCCCC'
# }

server_port = 60001
server_socket = socket(AF_INET, SOCK_DGRAM)
server_socket.bind(('', server_port))
print('Net+ Web Server 시작')
index = {
    '1': 'AAAAAA',
    '2': 'BBBBBB',
    '3': 'CCCCCC',
    '4': 'DDDDDD',
    '5': 'EEEEEE',
    '6': 'FFFFFF',
    '7': 'GGGGGG',
    '8': 'HHHHHH',
    '9': 'JJJJJJ',
}
while True:
    client_request, client_address = server_socket.recvfrom(2048)
    json_message = Packet.parse(client_request)
    print(f'Client에게 받은 내용: {json_message}')
    if json_message['type'] == "GET_INDEX":
        print('2. 선택한 영화의 주소를 반환한다')
        response = {
            'movie_id': json_message['movie_id'],
            'index_url': f'https://index.netplus.com/{index[json_message['movie_id']]}'
        }
        server_socket.sendto(Packet.make('RESPONSE_INDEX', **response), client_address)