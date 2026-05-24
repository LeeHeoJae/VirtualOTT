import threading
from socket import *

from config_manager import ConfigManager
from dashboard import DashBoard
from packet import Packet
from streaming_client import StreamingClient
import tkinter as tk


def main():
    client_socket = socket(AF_INET, SOCK_DGRAM)
    print('1. 영화를 선택한다')
    selected_movie_url = select_movie(client_socket)
    print('3. Local DNS 서버에게 query를 전달한다')
    manifest = fetch_manifest(client_socket, selected_movie_url)
    print('9. abCDN서버를 선택하여 전송한다')
    streaming_client = StreamingClient(client_socket, manifest)
    streaming_client.start_streaming()
    root = tk.Tk()
    dashboard = DashBoard(root, streaming_client)
    listener = threading.Thread(target=input_listener,
                                args=(streaming_client, client_socket, root),
                                daemon=True)
    listener.start()
    root.mainloop()


def input_listener(streaming_client,client_socket, root):
    while True:
        user_input = input().strip().lower()
        if user_input == 'q' or user_input == 'ㅂ':
            print('스트리밍 종료')
            streaming_client.stop_event.set() # 플레이어 종료
            streaming_client.send_stream_stop() # 스트리밍 서버 종료
            client_socket.close()
            root.after(0, root.destroy)
            break
def select_movie(client_socket):
    index = input('영화의 인덱스를 입력해주세요: ')
    request_packet = Packet.make('GET_INDEX', movie_id=index)
    client_socket.sendto(request_packet, ConfigManager().get_address('netplus_web_server'))
    web_response, web_address = client_socket.recvfrom(1024)
    response_message = Packet.parse(web_response)
    print(f'Net+ 웹 서버에게 받은 내용: {response_message}')
    if response_message['type'] == 'RESPONSE_INDEX':
        print(f'선택된 영화의 주소를 불러왔습니다. {response_message['index_url']}')
        return response_message['index_url']
    else:
        print('예상치 못한 패킷이 왔습니다.')
        return None


def fetch_manifest(client_socket, selected_url):
    print('LDNS를 통해 Manifest 파일을 불러옵니다.')
    request_packet = Packet.make('QUERY', index_url=selected_url)
    client_socket.sendto(request_packet, ConfigManager().get_address('local_dns_server'))
    ldns_response, ldns_address = client_socket.recvfrom(1024)
    response_message = Packet.parse(ldns_response)
    print(f'LDNS 서버에게 받은 내용: {response_message}')
    if response_message['type'] == 'MANIFEST':
        print(f'Manifest 파일을 불러왔습니다.{response_message['manifest']}')
        return response_message['manifest']
    else:
        print('예상치 못한 패킷이 왔습니다.')
        return None


if __name__ == '__main__':
    main()
