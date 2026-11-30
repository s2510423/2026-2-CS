import microbit
import radio
import time

# 1차원 모스부호 룩업테이블 정의
nah = None
M_LUT = [
    nah,' ','E','T','I',
    'A','N','M','S','U',
    'R','W','D','K','G',
    'O','H','V','F',nah,
    'L',nah,'P','J','B',
    'X','C','Y','Z','Q'
] + [nah]*228
M_etc = {
    32  : '5'   ,
    33  : '4'   ,
    35  : '3'   ,
    39  : '2'   ,
    47  : '1'   ,
    48  : '6'   ,
    50  : '/'   ,
    54  : '('   ,
    56  : '7'   ,
    60  : '8'   ,
    62  : '9'   ,
    63  : '0'   ,
    76  : '?'   ,
    85  : '.'   ,
    94  : "'"   ,
    97  : '-'   ,
    109 : ')'   ,
    115 : ','   ,
    120 : ':'   ,
    256 : True  ,
} 
for i in M_etc.keys(): 
    M_LUT[i] = M_etc[i]
Morse = tuple(M_LUT)
del M_LUT, M_etc, nah

class Radio:                                                        # 라디오 송수신용 클래스
    def __init__(self): 
        self.group = 0                                              # 라디오 통신그룹 초기화
        radio.on()                                                  # 라디오 모듈 활성화
    def config(self, plusminus:bool = True):                        # plusminus -> True: group +1 // False: group -1
        radio.off()
        self.group = self.group-1+2*(plusminus)                     # if문 없이 수식으로 bool -> +- 1 변환
        if self.group < 0 : self.group = 255                        # 오버플로우/언더플로우 예외처리
        elif self.group > 255 : self.group = 0
        radio.config(group=self.group, channel=81)                  # 라디오 그룹 재정의
        radio.on()
        return self.group                                           # 디버깅용 리턴값: 라디오 그룹 정수값 반환
    def send(self,data):
        radio.send_bytes(data)                                      # 라디오: 바이트 송신
    def receive(self):
        data = radio.receive_bytes()                                # 바이트 수신 대기 및 수신
        return data                                                 # 수신된 값 반환
    
class Display:                                                      # 으흐흐흐 출처불명입니다 히히히
    BK      = 0b1000                                                # backLight
    EN      = 0b0100                                                # enable
    DT      = 0b0001                                                # data
    CLEAR   = 0b00000001                                            # clearDisplay: Requires 2ms(2000 us) of Delay.
    FUNC    = 0b00101000                                            # functionInitializetaion: 4-bit, 2-line, 5*8dot-font
    ENTRY   = 0b00000110                                            # entryModeSet: left to right
    CURSOR_W= 0b00001111                                            # displayAndCursorSet: display-on, cursor-on,  cursor-block-blink-on
    CURSOR_R= 0b00001100                                            # displayAndCursorSet: display-on, cursor-off, cursor-block-blink-off
    LINE1   = 0b10000000                                            # moveToLine1
    LINE2   = 0b11000000                                            # moveToLine2
    SPACE   = 0b00010100                                            # goToNextColon
    BACK    = 0b00010000                                            # goToPreviousColon
    INIT    = (0x33, 0x32, FUNC, ENTRY, CLEAR)                      # initialization sequence
    def __init__(self):
        self.offset = 0                                             # print 시 줄바꿈 제어용 변수 초기화
        self.digit = 0b1                                            # 센티널 비트 포함된 bool형 문자 변수 초기화
        microbit.i2c.init()                                         # i2c 활성화                  
        self.a = 0                                                  # handshake 함수 대기화면 표시용
        while len(microbit.i2c.scan()) != 1: microbit.sleep(100)    # i2c 디스플레이 연결 대기
        self.addr = microbit.i2c.scan()[0]                          # 가장 처음 연결된 i2c 기기를 디스플레이로 설정 
        self.init()                                                 # 하단의 init(self) 메서드 실행
    def write(self,character,is_data=True,wait=10):                 # is_data -> True: 문자열 // False: 명령어
        if isinstance(character,bytes) or isinstance(character,bytearray):
            character = int(character[0])                           # character가 바이트 배열 형태일 시 첫 성분만 정수형으로 캐스팅하여 사용
        if character < 0 or character > 256: raise ValueError       # character가 처리 범위 밖 -> 예외처리
        if character == self.CLEAR: wait = 1500                     # 화면 초기화 명령어 입력 시 E펄스 간격 자동 조정
        byte = (                                                    # 출력 시퀀스에 맞추어 니블 형태로 분할
            character & 0b11110000,
            (character & 0b1111) << 4
            )
        if is_data: nbl = self.BK|self.DT                           # 하위 바이트 정의
        else: nbl = self.BK
        for nibble in byte:                                         # LiquidCrystalDisplay1602 i2c 기기 표준 레지스터 기반 펄스 신호
            microbit.i2c.write(self.addr,bytes([nibble|nbl|self.EN]))
            time.sleep_us(1)
            microbit.i2c.write(self.addr,bytes([nibble|nbl]))
            time.sleep_us(wait)
    def init(self): 
        self.buffer = bytearray()                                   # 출력 버퍼 초기화
        for cmd in self.INIT: self.write(cmd,False)                 # 초기화 시퀀스 실행
    def cursor(self,RW:bool=True):                                  # 출력창 커서 설정: RW -> True: Read // False: Write
        self.init()
        if RW: self.write(self.CURSOR_R,False)                      # Read : 커서 깜빡임 없음
        else : self.write(self.CURSOR_W,False)                      # Write: 커서 깜빡임 있음 
    def print(self,string, RW=True, is_data=True, encoded=False):   # encoded -> True: LUT 매핑 완료된 바이트 배열 // False: 매핑되지 않은 바이트 배열
        self.cursor(RW)                                             # 커서 설정
        if isinstance(string,str): self.buffer = bytearray([ord(digit) for digit in string])
                                                                    # str형 문자열 입력 -> 자동 인코딩
        elif encoded: pass                                          # 인코딩된 바이트배열: 그냥 넘어가기
        else: self.buffer = bytearray([ord(Morse[digit]) for digit in string])
                                                                    # 인코딩되지 않은 바이트배열: 인코딩
        for i,digit in enumerate(self.buffer):                      # i: 글자수, digit: 글자
            if i<self.offset: continue                              # 표시 시작점 설정
            if i==16+self.offset: self.write(self.LINE2,False)      # 시작점으로부터 16글자 꽉 찼을 시 줄바꿈
            self.write(digit,is_data)                               # digit에 저장한 문자열로 write 메서드 실행
    def move(self,toRight=True,RW=True):                            # 글자수가 디스플레이를 벗어날 시 줄바꿈 제어로직
        offset = self.offset + (-1+(2*toRight))*16                  # toRight -> True: offset = self.offset + 16 // False: offset = self.offset - 16
        if 0<=offset<len(self.buffer):self.offset = offset          # 경계조건 검증후 self.offset 갱신
        self.print(self.buffer, RW, encoded=True)                   # 갱신된 self.offset 적용하여 print 메서드 실행
    def handshake(self,send=True):                                  # 핸드셰이킹 대기화면
        wave = ((9,8,7,8,9),(8,7,6,7,8),(7,6,5,6,7),(8,7,6,7,8),(9,8,7,8,9))
                                                                    # 대기화면 그래픽 매직넘버 배열
        result = str()                                              # 실시간 갱신용 Image 스트링
        for i in wave: 
            for j in i: result += str((j*(-1+self.a)%10))           # wave 2차원 배열의 모든 성분을 순회, 수신시 수렴형 / 발신시 발산형 펄스 패턴
            result += ':'
        microbit.display.show(microbit.Image(result))               # micro:bit 5x5 LED 매트릭스에 화면 표시
        microbit.sleep(15)                                          # 최소한의 딜레이
        self.a=(self.a+1)%10                                        # 마이크로비트 5x5 LED 매트릭스 처리범위 내에서 a값 변화
class Buffer:                                                       # 입력 버퍼 클래스
    def __init__(self): 
        self.digit = 0b1                                            # 글자 변수 초기화: 센티널 비트 포함
        self.string = bytearray()                                   # 문자열 저장용 상수 
    def add(self,bit:bool):                                         # self.digit 뒤에 bit 붙이기
        if self.digit <= 128: self.digit = (self.digit << 1) | int(bit) 
        else: self.digit = 0b1                                      # 한글자 용량 오버플로우
        return self.digit                                           # 갱신된 self.digit 반환
    def newDigit(self):                                             # self.digit 갱신
        digit = Morse[self.digit]                                   # digit 변수에 self.digit의 LUT 매핑 결과 할당
        if digit == True: self.string = self.string[:-1]            # 백스페이스 구현
        elif digit: self.string.append(self.digit)                  # self.digit의 LUT 매핑 결과를 self.string에 추가
        self.digit = 0b1                                            # self.digit 초기화
    def send(self): 
        string = self.string                                        # self.string의 값을 지역변수에 대입
        self.string = bytearray()                                   # self.string 초기화
        return bytes(string)                                        # bytearray인 string을 bytes로 타입캐스팅하여 반환
    def receive(self, string:bytearray):    
        return bytes([Morse[digit] for digit in string])            # 인자로 받은 bytearray의 모든 성분을 문자열로 변환하여 반환
class Button: 
    NOPE =  0b00                                                    # 안 누름
    DOWN =  0b10                                                    # 길게 눌려있음
    SHRT =  0b01                                                    # 짧게 눌림
    LONG =  0b11                                                    # 길게 눌림
    def __init__(self,func=microbit.button_a.is_pressed,thres:int=400):
        self.state = [self.NOPE,self.NOPE]                          # state[0]: 현재 // state[1]: 바로 직전
        self.pressedTime = 0                                        # 당연히 눌린시간
        self.clockTime = time.ticks_ms()                            # 현재시간
        self.func = func                                            # 인자로 전달된 함수. 마이크로비트 버튼 함수를 의도했으나... 다른것도 작동할지도?
        self.thres = thres                                          # 롱터치 판단기준 타임아웃. 
        if self.thres <= 0: raise ValueError                        # 롱터치 타임아웃 무결성 검사
    def update(self):
        state = self.func()                                         # func의 리턴값(bool)으로 상태를 갱신
        currentTime = time.ticks_ms()                               # 시간 비교용 변수
        if state:                                                   # 눌렸다면 self.clockTime과 비교해서 눌린 시간 합산 
            self.pressedTime += time.ticks_diff(currentTime, self.clockTime)
        else: self.pressedTime = 0                                  # 안 눌렸으면 눌린시간은 0
        self.clockTime = currentTime                                # self.clockTime 갱신
        self.state[1] = self.state[0]                               # 현재상태 -> 이전상태 갱신
        self.state[0] = [self.NOPE,self.NOPE,self.SHRT,self.LONG][(state<<1)|(self.pressedTime>=self.thres)]
        return self.state                                           # 현재상태 갱신 및 현재/이전 상태 리스트 반환
    def __call__(self):                                             # 객체 호출 메서드 
        self.update()                                               # 선생님 정말 죄송합니다 저 이거 하나하나 다 달다가 정신병 걸릴거 같습니다
        if   self.state == [self.LONG,self.SHRT]:  return self.LONG # '눌린 상태로 방금 눌린시간이 thres보다 길어졌어요!' -> 길게 눌림 
        elif self.state == [self.NOPE,self.SHRT]:  return self.SHRT # '눌린 상태로 thres 되기 전에 뗐어요!' -> 짧게 눌림
        elif self.state == [self.LONG,self.LONG]:  return self.DOWN # 'thres 지났는데 누르고 있어요!' -> 길게 눌려있음
        else:                                      return self.NOPE # 나머지 -> 안 누름
class Controller:                                                   # 양측 버튼 조합 컨트롤러 하드웨어 객체
    N = 0b000                                                       # N -> 안 누름
    B = 0b010                                                       # B -> B를 누름
    A = 0b100                                                       # A -> A를 누름
    S =   0b0                                                       # S -> 짧게 누름
    L =   0b1                                                       # L -> 길게 누름
                                                                    # => 0b{A}{B}{L/S}
    LUT_RAW = (                                                     # 네네 오른쪽 이 표 맞습니다 하하    ________________________
        N,                                                          # 00                            | ab | binary | n  | CMD |
        S|B,                                                        # 01                            |____|________|____|_____|
        N,                                                          # 02                            |    |        |    |     |
        L|B,                                                        # 03                            | nn | 0b0000 | 0  |  NO |
        S|A,                                                        # 04                            | ns | 0b0001 | 1  |  SB |
        N,                                                          # 05                            | nl | 0b0011 | 3  |  LB |
        N,                                                          # 06                            | sn | 0b0100 | 4  |  SA |
        N,                                                          # 07                            | ss | 0b0101 | 5  |  NO |
        N,                                                          # 08                            | dd | 0b1010 | 10 |  AB |
        N,                                                          # 09                            | ln | 0b1100 | 12 |  LA |
        L|A|B,                                                      # 10                            |____|________|____|_____|
        N,                                                          # 11                         => 앞의 Button 객체를 호출했을 때 
        L|A,                                                        # 12                            나오는 2-digit 반환값 두개를 
        N,                                                          # 13                            이어붙였을 때의 결과값의 해석
        N,                                                          # 14
        N,                                                          # 15
        N                                                           # 16
    )
    def __init__(self):                                             # A,B 버튼 의존성 주입
        self.a, self.b = Button(),Button(microbit.button_b.is_pressed)
        self.lut(0,1,2,3,4,5)                                       # 에러 방지용 임시 LUT 할당
    def lut(self,N,SB,LB,SA,LA,AB):                                 # 버튼 동작에 따른 단일 함수 및 메서드 실행용 룩업테이블
        self.N  = N                                                 # Nothing.  아무 동작 없는 idle 상황.
        self.SB = SB                                                # Short-B.  B를 짧게 눌렀을 때.
        self.LB = LB                                                # Long -B.  B를 길게 눌렀을 때.
        self.SA = SA                                                # Short-A.  A를 짧게 눌렀을 때.
        self.LA = LA                                                # Long -A.  A를 짧게 눌렀을 때.
        self.AB = AB                                                # A  -  B.  A,B 둘다 눌렀을 때.
        self.LUT = [self.N,self.N,self.SB,self.LB,self.SA,self.LA,self.N,self.AB]
    def update(self):                                               # 0b(A: {Long:11}/{Short:01}/{No:00})(B: sameAsA) -> self.LUT_RAW
        val = (self.a()<<2)|(self.b())                              # 버튼 조작에 따라 앞의 표 속 내용에 맞게 2진수 데이터를 구성 및 반환
        return self.LUT_RAW[val]                                    # 지금 솔직히 좀 후회돼요. 
    def __call__(self):                                             # 0b(A)(B)(L/S) -> [N,N,SB,LB,SA,LA,N,AB] -> self.LUT
        return self.LUT[self.update()]                              # 입력 받고 결과로 나온 함수 반환
class Status:                                                       # FSM 상태 객체 공통부모 클래스
    def __init__(self,machine,controller, buffer, display, radio):  # 멤버 변수 초기화 및 의존성 주입
        self.activated = False                                      # activated: '이 상태가 활성화되었는가?'
        self.reset = False                                          # reset: '이거 리셋 해야되나?'
        self.clockTime = [time.ticks_ms()]*2                        # [0]: 최신 // [1]: 직전(비교용)
        self.machine, self.controller, self.buffer, self.display, self.radio = machine, controller, buffer, display, radio
    def wait(self,waitingTime):
        self.clockTime[0] = time.ticks_ms()                         # 현재 시간 갱신
        if time.ticks_diff(self.clockTime[0],self.clockTime[1]) >= waitingTime: 
            self.clockTime[1] = self.clockTime[0]                   # 직전 시간과 현재 시간 사이 간격이 인자로 주어진 waitingTime 이상이 되면 직전시간을 현재시간으로 업데이트
            return True                                             # 대기 완료를 의미하는 True 반환
        return False                                                # 대기 미완료를 의미하는 False 반환
    def toWait(self):                                               # n 메서드와 조합되어 비동기 대기 함수로 작용함.
        self.reset = True                                           # 핵심 플래그
        self.clockTime[1] = time.ticks_ms()                         # 대기 시작 시점 갱신
    def n(self, string=None):                                       # 기본 대기 상태
        if self.reset and self.wait(6000):                          # reset 플래그가 True일 때만 활성화되며 6초간 비동기 대기
            self.display.init()                                     # 디스플레이 초기화
            if string: self.display.print(string)                   # 대기 후 필요시 문자열 표시
            self.reset = False                                      # reset 플래그 원상복귀
            return True
    def enter(self): microbit.display.clear()                       # 상태 진입 시 발동 메서드
    def __call__(self,prev,n,sb,lb,sa,la,ab):                       # 반복 호출로 FSM 상태 구현. prev는 이전 상태
        if not self.activated:                                      # 상태 초기 전환 시퀀스
            self.controller.lut(n,sb,lb,sa,la,ab)                   # 컨트롤러 룩업테이블 초기화
            prev.activated = False                                  # 이전상태 활성화 플래그 해제
            self.activated = True                                   # 현재상태 활성화 플래그 켜기
            self.display.init()                                     # 디스플레이 초기화
            self.enter()                                            # 상태 진입 시 발동 메서드
        result = self.controller()()                                # 컨트롤러 조작 감지
        if result is None: result = self                            # 룩업테이블 내 함수가 반환값이 없을 경우 자기 자신을 반환
        return result                                               # 저... 그만할까요?
def center(self,length):                                            # 어림도 없는 말씀. 텍스트 중앙정렬 함수 없어서 만듭니다
    return ((length-len(self))//2)*' ' + self + ((length-len(self))-(length-len(self))//2)*' '
class Idle      (Status):                                           # 초기 대기 상태
    def enter(self):                                                # 상태 진입 메서드
        microbit.display.clear()                                    # 5x5 LED Matrix 초기화
        self.display.print('Brainless  Morse  Communicator  ')      # 시그니처 프레이즈
    def n (self):                                                   # 수신 대기
        super().n('Brainless  Morse  Communicator  ')               # 특정 동작 후 6초 경과시 시그니처 프레이즈 출력
        if self.radio.receive() == self.machine.REQ:                # REQ 패킷 수신 시
            return self.machine.getRequest(self)                    # 요청수신 상태로 전환
    sb_string = center("Radio Group +1",16)
    def sb(self):                                                   # 주파수 올리기
        self.radio.config(True)                                     # 라디오 설정 변경
        string = self.sb_string + center(("CurrentGroup:"+str(self.radio.group)),16)
        self.display.print(string)                                  # 주파수 변경 사항을 디스플레이에 표시
        self.toWait()                                               # 6초후 지움
    def lb(self):                                                   # 발신시작
        return self.machine.send
    sa_string = center("Radio Group -1",16)
    def sa(self):                                                   # 주파수 내리기
        self.radio.config(False)                                    # 라디오 설정 변경
        string = self.sa_string + center(("CurrentGroup:"+str(self.radio.group)),16)
        self.display.print(string)                                  #주파수 변경 사항을 디스플레이에 표시
        self.toWait()                                               # 6초후 지움
    def la(self):                                                   # 발신시작
        return self.lb()
    def ab(self):                                                   # 수신 대기
        return self.n()
    def __call__(self,prev:Status):                                 # 상태 변경: 객체 자체를 호출
        return super().__call__(prev,self.n,self.sb,self.lb,self.sa,self.la,self.ab)
class GetRequest(Status):                                           # 요청 수신 상태
    def n (self):                                                   # 알림벨 노출
        self.display.handshake(False)                               # micro:bit 5x5 LED Matrix 애니메이션 노출
        if super().n():                                             # 특정 동작 후 6초 경과시
            return self.machine.idle                                # 초기 대기 상태로 전환
    sb_string = center("[Rejected]",16)                             
    def sb(self):                                                   # 거절
        self.radio.send(self.machine.NACK)                          # 라디오 NACK 패킷 송신 
        self.display.print(self.sb_string)                          # 거절 화면 표시
        self.toWait()                                               # 6초후 초기 대기 화면으로 전환
    def lb(self):                                                   # 거절
        return self.sb()
    def sa(self):                                                   # 수신
        self.radio.send(self.machine.ACK)                           # 라디오 ACK 패킷 송신
        return self.machine.receive                                 # 메시지 수신 상태로 전환
    def la(self):                                                   # 수신
        return self.sa()
    def ab(self):                                                   # 알림벨 노출
        return self.n()
    def __call__(self,prev:Status):                                 # 상태 변경: 객체 자체를 호출
        return super().__call__(prev,self.n,self.sb,self.lb,self.sa,self.la,self.ab)
class Receive   (Status):                                           # 메시지 수신 상태
    def enter(self):                                                # 상태 진입 메서드
        microbit.display.clear()                                    # micro:bit 5x5 LED Matrix 초기화
        self.display.offset = 0                                     # 화면 옮김 초기화
    def sb(self):                                                   # 다음 줄로 화면 옮김
        self.display.move(True)
    def lb(self):                                                   # 종료
        self.radio.send(self.machine.DONE)
        return self.machine.idle 
    def sa(self):                                                   # 이전 줄로 화면 옮김
        self.display.move(False)
    def la(self):                                                   # 종료
        return self.lb()
    def ab(self):                                                   # 종료
        return self.lb()
    def __call__(self,prev:Status):                                 # 상태 변경: 객체 자체를 호출
        result = super().__call__(prev,self.n,self.sb,self.lb,self.sa,self.la,self.ab)
        digits = self.radio.receive()                               # 라디오 통해 메시지 받아오기
        self.display.print(digits)                                  # 화면에 메시지 띄우기
        return result
class Send      (Status):
    def enter(self):                                                # 상태 진입 메서드
        microbit.display.clear()                                    # micro:bit 5x5 LED Matrix 초기화
        self.display.cursor(False)                                  # 커서 깜빡임 활성화
        self.buffer.string = bytearray()                            # 버퍼 초기화
    def sb(self):                                                   # 선 입력
        self.buffer.add(True)
    def lb(self):                                                   # 다음 글자
        self.buffer.newDigit()                                      # 버퍼 글자 넘기기
        if len(self.buffer.string) >= 32: window = -32              # 버퍼 길이가 32자 초과일 시 오른쪽 정렬
        else: window = 0                                            # 버퍼 길이 문제 없을 시 첫글자부터 왼쪽정렬
        self.display.print(self.buffer.string[window:],False)       # 정렬 활성화
    def sa(self):                                                   # 점 입력
        self.buffer.add(False)
    def la(self):                                                   # 다음 글자
        return self.lb()
    def ab(self):                                                   # 작성 완료 및 발신
        self.lb()                                                   # 글자 넘기기
        self.radio.send(self.machine.REQ)                           # 통신 요청 패킷 송신
        self.display.print("  Waiting  for    ACK  Sign...  ")      # 허가 패킷 대기 중임을 디스플레이에 표시
        microbit.display.clear()                                    # micro:bit 5x5 LED Matrix 핸드셰이크 애니메이션 노출
        while True:                                                 # 패킷 수신 시까지 무한루프
            self.display.handshake()                                # micro:bit 5x5 LED Matrix 핸드셰이크 애니메이션 노출
            get = self.radio.receive()                              # 라디오 수신 값 확인
            if get == self.machine.ACK:                             # ACK 수신 시
                ack = True                                          # ack 플래그 활성화
                break                                               # 루프 탈출
            elif get == self.machine.NACK:                          # NACK 수신 시
                ack = False                                         # ack 플래그 비활성화
                break                                               # 루프 탈출
            else: continue                                          # 해당 사항 없을 시 continue
        microbit.display.clear()                                    # micro:bit 5x5 LED Matrix 초기화
        if ack:                                                     # ack 플래그 활성화 상태일 시
            self.radio.send(self.buffer.send())                     # 버퍼 내용 라디오로 송신
            self.display.print(" [ACK Returned] ")                  # 허가 수신 내용을 디스플레이로 표시
            while True:                                             # 상태 전환 전까지 무한루프
                self.display.handshake()                            # micro:bit 5x5 LED Matrix 핸드셰이크 애니메이션 노출
                if self.radio.receive() == self.machine.DONE:       # DONE 패킷 받을 시
                    return self.machine.idle                        # 초기 대기 상태로 전환
        else:                                                       # ack 플래그 비활성화 상태일 시
            self.display.print("[NACK  Returned]")                  # 거절 수신 내용을 디스플레이로 표시
            while True:                                             # 버튼 조작 감지 시 초기 대기 상태로 전환
                if microbit.button_a.was_pressed() or microbit.button_b.was_pressed(): return self.machine.idle
    def __call__(self,prev:Status):                                 # 상태 변경: 객체 자체를 호출
        return super().__call__(prev,self.n,self.sb,self.lb,self.sa,self.la,self.ab)
class Machine: 
    REQ = bytes([19])                                               # Early-Middle 1900's: The Age of You-Know-Where
    ACK = bytes([33])                                               # 1933: The Arise
    NACK= bytes([45])                                               # 1945: The Downfall
    DONE= bytes([49])                                               # 1949: The Division
    def setup(self):                                                # 하드웨어 의존성 주입
        self.controller = Controller(                                                           )
        self.buffer     = Buffer    (                                                           )
        self.display    = Display   (                                                           )
        self.radio      = Radio     (                                                           )
        self.idle       = Idle      ( self, self.controller,self.buffer,self.display,self.radio )
        self.getRequest = GetRequest( self, self.controller,self.buffer,self.display,self.radio )
        self.receive    = Receive   ( self, self.controller,self.buffer,self.display,self.radio )
        self.send       = Send      ( self, self.controller,self.buffer,self.display,self.radio )
        self.state = [self.idle, self.idle, self.idle]              # 상태 타임라인 제어용 리스트
    def loop(self):                                                 # 상태 갱신 루프
        while True:                                                 # 2: 이전 상태 // 1: 현재 상태 // 0: 새로운 상태
            self.state[0] = self.state[1](self.state[2])            # 1,2를 통해 0을 도출
            self.state[2] = self.state[1]                           # 2의 자리를 1로 갱신
            self.state[1] = self.state[0]                           # 1의 자리를 0으로 갱신
machine = Machine()                                                 # 머신 객체 선언
machine.setup()                                                     # 하드웨어 의존성 주입 
machine.loop()                                                      # 메인 루프 진입
# 길고 따분한 코드 끝까지 읽어주셔서 감사합니다. 
# 직접 읽으시기에는 너무도 길고 시간이 많이 든다는 점 또한 알고 있습니다. 
# 직접 읽어주셨다면 그 정성에 감사드리고, 직접 읽으시기 힘드신 상황이셨더라도 항상 최선을 다해 가르쳐주셔서 감사드립니다.
# 달달한 간식이라도 하시면서 힘내시고 남은 수행평가 채점도 화이팅입니다!