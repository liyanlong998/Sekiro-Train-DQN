import cv2
import numpy as np
from screen_capture import grab_screen


class HealthBarAnalyzer:
    def __init__(self):
        # 定义四个截图区域
        self.lang_region = (119, 1007, 474, 1019)   # 狼的血条
        self.boss_region = (123, 119, 381, 130)     # BOSS血条
        self.dot1_region = (154, 95, 169, 105)     # dot1区域
        self.dot2_region = (126, 95, 139, 105)    # 新增的dot2区域（请替换为实际坐标）
        
        # 存储截图结果
        self.img_lang = None
        self.img_boss = None
        self.img_dot1 = None
        self.img_dot2 = None  # 新增dot2截图存储
        self.capture_time_lang = None
        self.capture_time_boss = None
        self.capture_time_dot1 = None
        self.capture_time_dot2 = None  # 新增dot2截图时间

    """截图并存储到类属性中"""    
    def capture_images(self):
        self.img_lang, self.capture_time_lang, _ = grab_screen(self.lang_region)
        self.img_boss, self.capture_time_boss, _ = grab_screen(self.boss_region)
        self.img_dot1, self.capture_time_dot1, _ = grab_screen(self.dot1_region)
        self.img_dot2, self.capture_time_dot2, _ = grab_screen(self.dot2_region)  # 新增dot2截图
        #print(f"截图完成: 狼血条截图时间 {self.capture_time_lang:.2f}秒, BOSS血条截图时间 {self.capture_time_boss:.2f}秒, dot1截图时间 {self.capture_time_dot1:.2f}秒, dot2截图时间 {self.capture_time_dot2:.2f}秒")
    
    
    """分析灰度图像像素分布"""
    def analyze_grayscale(self, img):
        intervals = ["0-10", "11-20", "21-30", "31-40", "41-50", 
                     "51-55", "55-60", "61-70", "71-75", "76-80", "81-90", "91-100",
                    "101-150", "151-180", "181-185", "186-190","191-255"]
        
        # 转换为灰度图
        if len(img.shape) == 3:
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        else:
            gray = img
        
        # 统计各区间像素数量
        counts = []
        for interval in intervals:
            if '-' in interval:
                low, high = map(int, interval.split('-'))
                count = np.sum((gray >= low) & (gray <= high))
                counts.append(count)
        
        # 找到像素数量最多的区间
        max_count_idx = np.argmax(counts)
        max_interval = intervals[max_count_idx]
        max_count = counts[max_count_idx]
        
        # 生成格式化输出
        formatted_output = ""
        formatted_output += "\n" + "="*60 + "\n"
        formatted_output += "血条灰度分布:\n"
        formatted_output += "-" * 40 + "\n"
        for i in range(0, len(intervals), 3):
            line = ""
            for j in range(3):
                if i+j < len(intervals):
                    line += f"{intervals[i+j]:<10}: {counts[i+j]:<6}  "
            formatted_output += line + "\n"
        formatted_output += "="*60
        
        return max_interval, max_count, formatted_output
    

    """将血量映射的0-100"""
    def calculate_health(self):
        self.capture_images()
        
        lang_gray = cv2.cvtColor(self.img_lang, cv2.COLOR_BGR2GRAY)
        boss_gray = cv2.cvtColor(self.img_boss, cv2.COLOR_BGR2GRAY)
        
        lang_count = np.sum((lang_gray >= 76) & (lang_gray <= 80))
        boss_count = np.sum((boss_gray >= 55) & (boss_gray <= 60))

        max_count_lang = 3367
        max_count_boss = 885

        lang_health = int((lang_count /max_count_lang ) * 100) if lang_count > 0 else 0
        boss_health = int((boss_count / max_count_boss) * 100) if boss_count > 0 else 0

        return lang_health, boss_health
    
    """分析Dot1和Dot2区域中灰度值的像素分布"""
    def analyze_dots(self):

        # 确保已经有截图
        if self.img_dot1 is None or self.img_dot2 is None:
            self.capture_images()
        
        # 转换为灰度图
        dot1_gray = cv2.cvtColor(self.img_dot1, cv2.COLOR_BGR2GRAY)
        dot2_gray = cv2.cvtColor(self.img_dot2, cv2.COLOR_BGR2GRAY)
        
        # 统计灰度值在151-200之间的像素数量
        dot1_count = np.sum((dot1_gray >= 186) & (dot1_gray <= 190))
        dot2_count = np.sum((dot2_gray >= 186) & (dot2_gray <= 190))

        return dot1_count, dot2_count
   

    """分别显示四个区域的截图图像"""
    def visualize_images(self):
        if self.img_lang is None or self.img_boss is None or self.img_dot1 is None or self.img_dot2 is None:
            print("请先调用 capture_images() 方法进行截图")
            return
        
        # 调整图像大小以便更好地显示
        scale_factor = 5  # 放大倍数改为5倍
        
        # 调整狼血条图像大小
        h_lang, w_lang = self.img_lang.shape[:2]
        img_lang_resized = cv2.resize(self.img_lang, (w_lang * scale_factor, h_lang * scale_factor))
        
        # 调整BOSS血条图像大小
        h_boss, w_boss = self.img_boss.shape[:2]
        img_boss_resized = cv2.resize(self.img_boss, (w_boss * scale_factor, h_boss * scale_factor))
        
        # 调整dot1图像大小
        h_dot1, w_dot1 = self.img_dot1.shape[:2]
        img_dot1_resized = cv2.resize(self.img_dot1, (w_dot1 * scale_factor, h_dot1 * scale_factor))
        
        # 调整dot2图像大小
        h_dot2, w_dot2 = self.img_dot2.shape[:2]
        img_dot2_resized = cv2.resize(self.img_dot2, (w_dot2 * scale_factor, h_dot2 * scale_factor))
        
        # 在图像上添加标签
        cv2.putText(img_lang_resized, f"Wolf Health Bar ({w_lang}x{h_lang})", (10, 20), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(img_boss_resized, f"BOSS Health Bar ({w_boss}x{h_boss})", (10, 20), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(img_dot1_resized, f"Dot1 Region ({w_dot1}x{h_dot1})", (10, 20), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        cv2.putText(img_dot2_resized, f"Dot2 Region ({w_dot2}x{h_dot2})", (10, 20), 
                   cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1)
        
        # 分别显示四个图像
        cv2.imshow("Wolf Health Bar", img_lang_resized)
        cv2.imshow("BOSS Health Bar", img_boss_resized)
        cv2.imshow("Dot1 Region", img_dot1_resized)
        cv2.imshow("Dot2 Region", img_dot2_resized)
        
        print("按任意键关闭图像窗口...")
        cv2.waitKey(0)
        cv2.destroyAllWindows()
        
        # 返回分析结果
        lang_result = self.analyze_grayscale(self.img_lang)
        boss_result = self.analyze_grayscale(self.img_boss)
        dot1_result = self.analyze_grayscale(self.img_dot1)
        dot2_result = self.analyze_grayscale(self.img_dot2)  # 新增dot2分析
        
        return lang_result, boss_result, dot1_result, dot2_result


# 使用示例
if __name__ == "__main__":
    # 创建分析器实例
    analyzer = HealthBarAnalyzer()
    
    # 截图
    analyzer.capture_images()
    
    # 可视化并分析
    lang_result, boss_result, dot1_result, dot2_result = analyzer.visualize_images()
    
    # 显示狼血条分析结果
    max_interval, max_count, formatted_str = lang_result
    print("\n=== 狼血条分析结果 ===")
    print(f"像素最多的区间: {max_interval}")
    print(f"该区间像素数量: {max_count}")
    print(formatted_str)
    
    # 显示BOSS血条分析结果
    max_interval, max_count, formatted_str = boss_result
    print("\n=== BOSS血条分析结果 ===")
    print(f"像素最多的区间: {max_interval}")
    print(f"该区间像素数量: {max_count}")
    print(formatted_str)
    
    # 显示dot1区域分析结果
    max_interval, max_count, formatted_str = dot1_result
    print("\n=== Dot1区域分析结果 ===")
    print(f"像素最多的区间: {max_interval}")
    print(f"该区间像素数量: {max_count}")
    print(formatted_str)
    
    # 显示dot2区域分析结果
    max_interval, max_count, formatted_str = dot2_result
    print("\n=== Dot2区域分析结果 ===")
    print(f"像素最多的区间: {max_interval}")
    print(f"该区间像素数量: {max_count}")
    print(formatted_str)
    

    lang_health, boss_health = analyzer.calculate_health()
    print(lang_health, boss_health)







































        
