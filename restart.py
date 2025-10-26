import auto_keys
import time

def restart():
    print("死,restart")
    time.sleep(6)
    auto_keys.attack()
    time.sleep(0.1)
    auto_keys.lock_vision()
    time.sleep(0.1)
    print("开始新一轮")