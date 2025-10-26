import cv2
import numpy as np
import win32gui, win32ui, win32con, win32api
import time


'''
Args:
(left, top, x2, y2)
截取区域左上角坐标(left, top)
截取区域右上角坐标(x2, y2)

Returns:
tuple: (image, capture_time, region_info)
image: BGR格式的numpy图像数组
capture_time: 截图耗时(秒)
region_info: (left, top, width, height) 实际截图区域
'''

def grab_screen(region=None):
    # 记录开始时间
    start_time = time.time()
    
    # 获取桌面窗口
    hwin = win32gui.GetDesktopWindow()

    if region:
        #提供区域左上角的（x,y）和区域右下角的（x,y）
        #通过坐标计算出区域的宽度和高度
        left, top, x2, y2 = region
        width = x2 - left
        height = y2 - top
    else:
        #虚拟屏幕的宽度
        width = win32api.GetSystemMetrics(win32con.SM_CXVIRTUALSCREEN)
        #虚拟屏幕的高度
        height = win32api.GetSystemMetrics(win32con.SM_CYVIRTUALSCREEN)
        #虚拟屏幕左上角的x坐标
        left = win32api.GetSystemMetrics(win32con.SM_XVIRTUALSCREEN)
        #虚拟屏幕左上角的Y坐标
        top = win32api.GetSystemMetrics(win32con.SM_YVIRTUALSCREEN)

    #获取与指定窗口关联的设备上下文
    hwindc = win32gui.GetWindowDC(hwin)
    #从设备上下文句柄创建一个 DC 对象
    srcdc = win32ui.CreateDCFromHandle(hwindc)
    #创建一个与源设备上下文兼容的内存设备上下文。这是一个在内存中的虚拟绘图表面，不会直接显示在屏幕上
    memdc = srcdc.CreateCompatibleDC()
    #创建一个空的位图对象
    bmp = win32ui.CreateBitmap()
    #创建一个与源设备上下文兼容的位图
    bmp.CreateCompatibleBitmap(srcdc, width, height)
    #将位图选入内存设备上下文，“将画布放在画板上”
    memdc.SelectObject(bmp)

    # 执行位块传输，将屏幕内容复制到内存位图中
    # (0, 0)：目标区域的左上角坐标（在内存位图中）
    # (width, height)：要复制的区域尺寸
    # srcdc：源设备上下文（屏幕）
    # (left, top)：源区域的左上角坐标（在屏幕上）
    # win32con.SRCCOPY：复制操作的模式，表示直接复制源内容
    memdc.BitBlt((0, 0), (width, height), srcdc, (left, top), win32con.SRCCOPY)
    
    #从位图对象中获取原始的像素数据。
    signedIntsArray = bmp.GetBitmapBits(True)
    #将字节数据转换为NumPy数组
    img = np.frombuffer(signedIntsArray, dtype='uint8')
    #重塑数组的形状，使其表示图像
    img.shape = (height, width, 4)
    
    # 转换为BGR并返回，避免后续重复转换
    img = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    
    #删除源设备上下文对象，释放srcdc对象占用的系统资源
    srcdc.DeleteDC()
    #删除内存设备上下文对象，释放memdc对象占用的系统资源
    memdc.DeleteDC()
    #施放窗口设备上下文
    win32gui.ReleaseDC(hwin, hwindc)
    #删除位图对象
    win32gui.DeleteObject(bmp.GetHandle())
    
    end_time = time.time()
    
    return img, end_time - start_time, (left, top, width, height)




