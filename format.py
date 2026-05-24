# ms -> <xx:yy:zz:abc>
def format_time(ms):
    seconds = ms // 1000
    minutes = seconds // 60
    hours = minutes // 60

    ms_part = ms % 1000
    sec_part = seconds % 60
    min_part = minutes % 60

    return f"{hours:02d}:{min_part:02d}:{sec_part:02d}:{ms_part:03d}"


# <xx:yy:zz:abc, xx:yy:zz:abc> -> ms, ms
def parse_timestamp(timestamp):
    timestamp = timestamp[1:-1]

    start_time, end_time = timestamp.split(',')
    start_time = start_time.strip()
    end_time = end_time.strip()

    return deformat_time(start_time), deformat_time(end_time)


# xx:yy:zz:abc -> ms
def deformat_time(timestamp):
    hour, minute, second, ms = timestamp.split(':')
    result = int(ms)
    result += 1000 * int(second)
    result += 60 * 1000 * int(minute)
    result += 60 * 60 * 1000 * int(hour)
    return result
