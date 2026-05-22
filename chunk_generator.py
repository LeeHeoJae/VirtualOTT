import json

# 각 인코딩의 청크 길이 (ms단위)
CHUNK_SIZE = {
    "HQ": 2500,
    "MQ": 4000,
    "LQ": 8000
}

# 1번부터 9번에 해당하는 영상 길이
VIDEO_LENGTH = [
    27_300,  # 00:00:27:300
    38_700,  # 00:00:38:700
    49_100,  # 00:00:49:100
    61_400,  # 00:01:01:400
    74_900,  # 00:01:14:900
    86_200,  # 00:01:26:200
    99_500,  # 00:01:39:500
    1800_800,  # 00:30:00:800
    120_100  # 00:02:00:100
]


# ms를 xx:yy:zz:abc 포맷으로 변경
def format_time(ms):
    seconds = ms // 1000
    minutes = seconds // 60
    hours = minutes // 60

    ms_part = ms % 1000
    sec_part = seconds % 60
    min_part = minutes % 60

    return f"{hours:02d}:{min_part:02d}:{sec_part:02d}:{ms_part:03d}"


# 특정 인코딩에 맞는 청크 리스트 만들기
def generate_chunks_for_quality(total_length, chunk_size):
    chunks = []
    current_time = 0

    while current_time < total_length:
        next_time = current_time + chunk_size
        if next_time > total_length:  # 마지막의 경우..
            next_time = total_length

        chunk_str = f"<{format_time(current_time)}, {format_time(next_time)}>"
        chunks.append(chunk_str)
        current_time = next_time

    return chunks


result_data = {}

for i, length in enumerate(VIDEO_LENGTH):
    video_id = str(i + 1)
    result_data[video_id] = {
        "length": format_time(length),
        "chunks": {
            "HQ": generate_chunks_for_quality(length, CHUNK_SIZE["HQ"]),
            "MQ": generate_chunks_for_quality(length, CHUNK_SIZE["MQ"]),
            "LQ": generate_chunks_for_quality(length, CHUNK_SIZE["LQ"])
        }
    }
with open('chunk.json', 'w') as file:
    json.dump(result_data, file, indent=4)  # 줄바꿈은 스페이스바 4개
