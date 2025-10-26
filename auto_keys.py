import ctypes
import time

#获取Windows API中的SendInput函数，让我们可以调用它来模拟键盘和鼠标输入。
SendInput = ctypes.windll.user32.SendInput

#每一个物理按键都有一个唯一的扫描码，与键盘布局无关，更底层更可靠
W = 0x11
A = 0x1E
S = 0x1F
D = 0x20

M = 0x32
J = 0x24
K = 0x25
LSHIFT = 0x2A
#用R代替识破
R = 0x13
V = 0x2F

Q = 0x10
I = 0x17
O = 0x18
P = 0x19
C = 0x2E
F = 0x21

up = 0xC8
down = 0xD0
left = 0xCB
right = 0xCD

esc = 0x01

#鼠标常量
MOUSE_LEFT_DOWN = 0x0002
MOUSE_LEFT_UP = 0x0004


#定义了一个指向无符号长整型的指针类型
#用于满足Windows API对INPUT结构体的要求
#确保ctypes能够正确地将Python数据结构转换为C语言兼容的格式
PUL = ctypes.POINTER(ctypes.c_ulong)

#键盘输入结构体
class KeyBdInput(ctypes.Structure):
    _fields_ = [("wVk", ctypes.c_ushort),     #虚拟键码
                ("wScan", ctypes.c_ushort),   #硬件扫描码
                ("dwFlags", ctypes.c_ulong),  #按键标志
                ("time", ctypes.c_ulong),     #时间戳
                ("dwExtraInfo", PUL)]         #额外信息指针

#硬件输入结构体。用于模拟非键盘非鼠标的硬件输入（较少使用）
class HardwareInput(ctypes.Structure):
    _fields_ = [("uMsg", ctypes.c_ulong),         #硬件消息     
                ("wParamL", ctypes.c_short),      #消息参数低字
                ("wParamH", ctypes.c_ushort)]     #消息参数高字

#鼠标输入结构体
class MouseInput(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long),             #x方向相对移动
                ("dy", ctypes.c_long),             #Y方向相对移动
                ("mouseData", ctypes.c_ulong),     #滚轮数据或按钮数据
                ("dwFlags", ctypes.c_ulong),       #鼠标事件标志
                ("time",ctypes.c_ulong),           #时间戳
                ("dwExtraInfo", PUL)]              #额外信息指针

#输入联合体
class Input_I(ctypes.Union):
    _fields_ = [("ki", KeyBdInput),                #键盘输入
                 ("mi", MouseInput),               #鼠标输入
                 ("hi", HardwareInput)]            #硬件输入


#主输入结构体
class Input(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong),          #输入类型
                ("ii", Input_I)]                   #输入数据联合体


#函数的输入是键盘扫描码
def PressKey(hexKeyCode):
    #创建额外信息
    extra = ctypes.c_ulong(0)
    #创建一个空的联合体实例
    ii_ = Input_I()

    #填充键盘输入数据
    #虚拟键码wVk设为0，因为我们使用扫描码而不是虚拟键码
    #扫描码wScan：要按下的键的扫描码
    #标志位dwFlags：这是关键标志，0x0008表示我们使用扫描码
    #时间戳time：设为0，让系统自动处理时间
    #dwExtraInfo：指向额外信息的指针
    ii_.ki = KeyBdInput( 0, hexKeyCode, 0x0008, 0, ctypes.pointer(extra) )
    #输入类型为1，表示键盘输入
    #ii_：包含具体键盘数据的联合体
    x = Input( ctypes.c_ulong(1), ii_ )
    #发送输入到系统
    # 1 - nInputs：输入结构的数量（我们只发送1个）
    # ctypes.pointer(x) - pInputs：指向输入结构数组的指针
    # ctypes.sizeof(x) - cbSize：输入结构的大小（字节数）
    ctypes.windll.user32.SendInput(1, ctypes.pointer(x), ctypes.sizeof(x))


#标志位dwFlags：0x0008 | 0x0002 
# 0x0008表示扫描码
# 表示这是一个按键释放事件
def ReleaseKey(hexKeyCode):
    extra = ctypes.c_ulong(0)
    ii_ = Input_I()
    ii_.ki = KeyBdInput( 0, hexKeyCode, 0x0008 | 0x0002, 0, ctypes.pointer(extra) )
    x = Input( ctypes.c_ulong(1), ii_ )
    ctypes.windll.user32.SendInput(1, ctypes.pointer(x), ctypes.sizeof(x))


def click_left():
    """模拟鼠标左键点击"""
    extra = ctypes.c_ulong(0)
    ii_ = Input_I()
    
    # 按下鼠标左键
    ii_.mi = MouseInput(0, 0, 0, MOUSE_LEFT_DOWN, 0, ctypes.pointer(extra))
    x = Input(ctypes.c_ulong(0), ii_)
    ctypes.windll.user32.SendInput(1, ctypes.pointer(x), ctypes.sizeof(x))
    
    time.sleep(0.05)  # 短暂延迟
    
    # 释放鼠标左键
    ii_.mi = MouseInput(0, 0, 0, MOUSE_LEFT_UP, 0, ctypes.pointer(extra))
    x = Input(ctypes.c_ulong(0), ii_)
    ctypes.windll.user32.SendInput(1, ctypes.pointer(x), ctypes.sizeof(x))
    
    
def defense():
    PressKey(M)
    time.sleep(0.1)
    ReleaseKey(M)
    #time.sleep(0.1)
    
def attack():
    PressKey(J)
    time.sleep(0.1)
    ReleaseKey(J)
    #time.sleep(0.05)
    
def go_forward():
    PressKey(W)
    time.sleep(0.4)
    ReleaseKey(W)
    
def go_back():
    PressKey(S)
    time.sleep(0.4)
    ReleaseKey(S)
    
def go_left():
    PressKey(A)
    time.sleep(0.4)
    ReleaseKey(A)
    
def go_right():
    PressKey(D)
    time.sleep(0.4)
    ReleaseKey(D)
    
def jump():
    PressKey(K)
    time.sleep(0.1)
    ReleaseKey(K)
    #time.sleep(0.1)
    
def dodge():#闪避
    PressKey(R)
    time.sleep(0.1)
    ReleaseKey(R)
    #time.sleep(0.1)
    
def lock_vision():
    PressKey(V)
    time.sleep(0.3)
    ReleaseKey(V)
    time.sleep(0.1)
    
def go_forward_QL(t):
    PressKey(W)
    time.sleep(t)
    ReleaseKey(W)
    
def turn_left(t):
    PressKey(left)
    time.sleep(t)
    ReleaseKey(left)
    
def turn_up(t):
    PressKey(up)
    time.sleep(t)
    ReleaseKey(up)
    
def turn_right(t):
    PressKey(right)
    time.sleep(t)
    ReleaseKey(right)
    
def F_go():
    PressKey(F)
    time.sleep(0.5)
    ReleaseKey(F)
    
def forward_jump(t):
    PressKey(W)
    time.sleep(t)
    PressKey(K)
    ReleaseKey(W)
    ReleaseKey(K)
    
def press_esc():
    PressKey(esc)
    time.sleep(0.3)
    ReleaseKey(esc)
    
def dead():
    PressKey(M)
    time.sleep(0.5)
    ReleaseKey(M)

def heal():
    PressKey(O)
    time.sleep(0.05)
    ReleaseKey(O)