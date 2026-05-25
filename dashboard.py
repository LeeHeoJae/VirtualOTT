import tkinter as tk
from tkinter import ttk

from streaming_client import StreamingClient, format_time


class DashBoard:
    def __init__(self, root, client: StreamingClient):
        self.root = root
        self.client = client
        self.root.title('대쉬보드')
        self.root.geometry('500x400')

        # 창이 최상단에 뜨도록
        self.root.attributes('-topmost', True)

        self.encoding = tk.StringVar(value='HQ')
        self.r_buffer = tk.StringVar(value="0.000")
        self.status = tk.StringVar(value='-')
        self.time = tk.StringVar(value='00:00:00:000')
        self.buffered_time = tk.StringVar(value='00:00:00:000')
        self.buffer = tk.StringVar(value='0 / 20')
        self.speed_time = tk.StringVar(value='1')

        self.create_widget()
        self.update_dashboard()

    def create_widget(self):
        frame = ttk.Frame(self.root, padding='20')
        frame.pack(fill=tk.BOTH, expand=True)

        ttk.Label(frame, text="현재 인코딩 화질:").grid(row=0, column=0, sticky=tk.W, pady=5)
        ttk.Label(frame, textvariable=self.encoding, font=("Arial", 10, "bold")).grid(row=0, column=1, sticky=tk.W,
                                                                                      pady=5)

        ttk.Label(frame, text="최신 R_buffer:").grid(row=1, column=0, sticky=tk.W, pady=5)
        ttk.Label(frame, textvariable=self.r_buffer).grid(row=1, column=1, sticky=tk.W, pady=5)

        ttk.Label(frame, text="현재 버퍼 개수:").grid(row=2, column=0, sticky=tk.W, pady=5)
        ttk.Label(frame, textvariable=self.buffer).grid(row=2, column=1, sticky=tk.W, pady=5)

        ttk.Label(frame, text="현재 재생 지점:").grid(row=3, column=0, sticky=tk.W, pady=5)
        ttk.Label(frame, textvariable=self.time).grid(row=3, column=1, sticky=tk.W, pady=5)
        ttk.Label(frame, text="버퍼된 지점:").grid(row=4, column=0, sticky=tk.W, pady=5)
        ttk.Label(frame, textvariable=self.buffered_time).grid(row=4, column=1, sticky=tk.W, pady=5)

        ttk.Label(frame, text="재생 진행률(현재시간/버퍼된시간):").grid(row=5, column=0, sticky=tk.W, pady=10)
        self.progress = ttk.Progressbar(frame, orient="horizontal", length=250, mode="determinate")
        self.progress.grid(row=5, column=1, sticky=tk.W, pady=10)

        ttk.Label(frame, text="시스템 메시지:").grid(row=6, column=0, sticky=tk.W, pady=5)
        ttk.Label(frame, textvariable=self.status).grid(row=6, column=1, sticky=tk.W, pady=5)

        ttk.Label(frame, textvariable=self.speed_time).grid(row=7, column=0, sticky=tk.W, pady=5)

        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=8, column=0, columnspan=2, sticky=tk.W, pady=15)

        ttk.Button(btn_frame, text='1배속', command=self.original_speed).grid(row=1, column=0, padx=3)
        ttk.Button(btn_frame, text='2배속', command=self.double_speed).grid(row=1, column=1, padx=3)

        ttk.Button(btn_frame, text='인코딩 업', command=self.encoding_up).grid(row=0, column=0, padx=3)
        ttk.Button(btn_frame, text='인코딩 다운', command=self.encoding_down).grid(row=0, column=1, padx=3)
        ttk.Button(btn_frame, text='인코딩 업, 강제 지연', command=self.enforce_blackout).grid(row=0, column=2, padx=3)

    def update_dashboard(self):
        self.encoding.set(self.client.encoding)
        self.r_buffer.set(f'{self.client.r_buffer:.4f}')
        self.buffer.set(f'{self.client.buffer.qsize()} / {self.client.BUFFER_MAX_SIZE}')
        self.time.set(format_time(self.client.current_time))
        self.buffered_time.set(format_time(self.client.buffered_time))
        if self.client.buffered_time > 0:
            ratio = (self.client.current_time / self.client.buffered_time) * 100
            self.progress['value'] = min(ratio, 100)
        self.speed_time.set('2배속' if self.client.is_double_speed else '1배속')
        is_chunk_done = self.client.current_chunk is None or self.client.current_chunk[
            'end_time'] <= self.client.current_time
        if self.client.is_blackout:
            self.status.set('블랙 아웃 발생')
        elif self.client.is_eof and self.client.buffer.empty() and is_chunk_done:
            self.status.set('영상 종료')
            return
        elif self.client.is_paused:
            self.status.set('퍼즈되었습니다.')
        elif self.client.buffer.qsize() == 0 and is_chunk_done and not self.client.is_eof:
            self.status.set('버퍼링 중...')
        elif self.client.is_overflowed:
            self.status.set('버퍼가 가득 참 (스트리밍 일시 중지)')
        else:
            self.status.set('재생 중')

        self.root.after(100, self.update_dashboard)

    def double_speed(self):
        print('속도를 2배속으로 변경합니다')
        self.client.is_double_speed = True

    def original_speed(self):
        print('속도를 1배속으로 변경합니다')
        self.client.is_double_speed = False

    def encoding_up(self):
        self.client.manual_upgrade()

    def encoding_down(self):
        self.client.manual_downgrade()

    def enforce_blackout(self):
        self.client.manual_upgrade(True)