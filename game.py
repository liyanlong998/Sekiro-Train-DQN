import cv2
import numpy as np
from screen_capture import grab_screen

WIDTH = 128
HEIGHT = 128
window_size = (700,300,1200,950)

def game_screen(window_size, width=128, height=128):
    """
    捕获屏幕并预处理图像

    参数:
    window_size: 屏幕捕获区域 (x, y, width, height)
    width: 输出图像宽度,默认128
    height: 输出图像高度,默认128

    返回:
    screen_gray: 预处理后的灰度图像
    """
    # 捕获屏幕
    img_game, _, _ = grab_screen(window_size)

    # 调整窗口大小
    img_resized = cv2.resize(img_game, (width, height))

    # 转换为灰度图
    screen_gray = cv2.cvtColor(img_resized, cv2.COLOR_BGR2GRAY)

    screen_normalized = screen_gray.astype(np.float32) / 255.0

    return screen_normalized


while True:
    try:
        # 获取游戏画面
        screen_gray = game_screen(window_size, width=128, height=128)
            
        # 显示画面
        cv2.imshow('111', screen_gray)
            
        # 检测按键，如果按下 'q' 则退出
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
                
    except Exception as e:
        print(f"捕获画面时出错: {e}")
        break
    
# 关闭所有OpenCV窗口
cv2.destroyAllWindows()
print("实时显示已关闭")



    

      
            



