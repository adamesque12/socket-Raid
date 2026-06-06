import socket       # 서버와 TCP 연결을 맺기 위한 모듈
import threading    # 수신/송신을 동시에 처리하기 위한 스레드 모듈
import time         # 딜레이 처리를 위한 모듈


# ---- 서버 메시지 계속 수신 (별도 스레드) ----
def receive(sock):
    while True:
        try:
            message = sock.recv(1024).decode()
            if message:
                print(message, end="", flush=True)
        except:
            print("서버와 연결이 끊겼습니다.")
            break

# TCP 소켓 생성 후 서버(127.0.0.1:9999)에 연결
sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
sock.connect(("127.0.0.1", 9999))

# 서버 첫 메시지 받을 때까지 잠깐 대기
time.sleep(0.3)

# 수신은 별도 스레드로 처리
threading.Thread(target=receive, args=(sock,), daemon=True).start()

# 송신은 메인 스레드에서 처리
while True:
    try:
        msg = input()
        sock.send((msg if msg else "\n").encode())
        time.sleep(0.3)
    except:
        break