from visdom import Visdom
import numpy as np
import time

class VisdomPlotter:
    def __init__(self, env_name='main', max_lines=200):
        self.viz = None
        self.env = env_name
        self.max_lines = max_lines
        self.log_lines = []  # 存储训练日志行
        self.attack_lines = []  # 存储攻击状态行
        self.stats_lines = []  # 存储回合统计行
        
        # 存储图表数据
        self.episode_data = {
            'total_rewards': [],
            'average_rewards': [],
            'losses': [],
            'hit_rates': []
        }
        
        try:
            self.viz = Visdom()
            if self.viz.check_connection():
                print("Visdom connected successfully!")
                # 创建训练监控窗口
                self.train_win_id = self.viz.text(
                    self._get_header_html('训练监控'),
                    env=self.env,
                    opts=dict(title='训练监控', width=1200, height=1000)
                )
                # 创建攻击状态窗口
                self.attack_win_id = self.viz.text(
                    self._get_header_html('攻击状态'),
                    env=self.env,
                    opts=dict(title='攻击状态', width=800, height=1000)
                )
                # 创建回合统计窗口
                self.stats_win_id = self.viz.text(
                    self._get_header_html('回合统计'),
                    env=self.env,
                    opts=dict(title='回合统计', width=2000, height=600)
                )
                
                # 创建四个图表窗口
                self._create_chart_windows()
                
            else:
                print("Visdom server not found. Run: python -m visdom.server")
                self.viz = None
        except Exception as e:
            print(f"Visdom init failed: {e}")
            self.viz = None
    
    def _create_chart_windows(self):
        """创建四个监控图表窗口"""
        if self.viz is None:
            return
            
        # 第一张图：回合总奖励
        self.total_reward_win = self.viz.line(
            X=np.array([0]),
            Y=np.array([0.0]),
            env=self.env,
            opts=dict(
                title='回合总奖励',
                xlabel='回合数',
                ylabel='总奖励',
                showlegend=True,
                width=500,
                height=400
            )
        )
        
        # 第二张图：回合平均奖励
        self.avg_reward_win = self.viz.line(
            X=np.array([0]),
            Y=np.array([0.0]),
            env=self.env,
            opts=dict(
                title='回合平均奖励',
                xlabel='回合数',
                ylabel='平均奖励',
                showlegend=True,
                width=500,
                height=400
            )
        )
        
        # 第三张图：损失值
        self.loss_win = self.viz.line(
            X=np.array([0]),
            Y=np.array([0.0]),
            env=self.env,
            opts=dict(
                title='训练损失',
                xlabel='回合数',
                ylabel='损失值',
                showlegend=True,
                width=500,
                height=400
            )
        )
        
        # 第四张图：命中率
        self.hit_rate_win = self.viz.line(
            X=np.array([0]),
            Y=np.array([0.0]),
            env=self.env,
            opts=dict(
                title='命中率',
                xlabel='回合数',
                ylabel='命中率',
                showlegend=True,
                width=500,
                height=400
            )
        )
    
    def _get_header_html(self, title):
        """生成带样式的HTML头部"""
        return f'''
        <div style="font-family: 'Arial', sans-serif;">
            <h2 style="color: #2E86AB; text-align: left; text-transform: uppercase; 
                       letter-spacing: 2px; margin-bottom: 20px; font-size: 24px;">
                {title}
            </h2>
        </div>
        '''
    
    def _get_log_html(self, lines, title):
        """生成带样式的日志HTML内容"""
        # 头部
        html_content = self._get_header_html(title)
        
        # 日志容器
        html_content += '''
        <div style="padding: 5px; margin-bottom: 15px;">
            <div style="background: white; border-radius: 8px; padding: 15px; 
                        box-shadow: 0 2px 4px rgba(0,0,0,0.1);">
        '''
        
        # 日志标题
        html_content += '''
        <div style="display: flex; justify-content: space-between; align-items: center; 
                    margin-bottom: 15px; padding-bottom: 10px; border-bottom: 2px solid #f0f0f0;">
            <span style="font-weight: bold; color: #333; text-transform: uppercase; 
                         font-size: 14px;">时间戳</span>
            <span style="font-weight: bold; color: #333; text-transform: uppercase; 
                         font-size: 14px;">{}</span>
        </div>
        '''.format(title)
        
        # 日志内容
        for i, line in enumerate(lines):
            # 交替行背景色
            bg_color = '#f8f9fa' if i % 2 == 0 else '#ffffff'
            
            # 解析时间戳和消息
            if '] ' in line:
                timestamp_part, message_part = line.split('] ', 1)
                timestamp = timestamp_part + ']'
                message = message_part
            else:
                timestamp = '[时间解析错误]'
                message = line
            
            html_content += f'''
            <div style="display: flex; justify-content: space-between; align-items: center;
                        padding: 8px 5px; background-color: {bg_color}; 
                        border-radius: 5px; margin-bottom: 5px;
                        transition: all 0.3s ease;">
                <span style="font-family: 'Courier New', monospace; font-weight: bold; 
                            color: #666; font-size: 12px; min-width: 100px;">
                    {timestamp}
                </span>
                <span style="font-family: 'Arial', sans-serif; font-weight: bold; 
                            color: #2c3e50; font-size: 16px; text-transform: uppercase;
                            letter-spacing: 0.5px; flex: 1; margin-left: 15px;
                            text-shadow: 0.5px 0.5px 1px rgba(0,0,0,0.1);">
                    {message}
                </span>
            </div>
            '''
        
        # 关闭容器
        html_content += '''
            </div>
        </div>
        '''
        
        # 统计信息
        html_content += f'''
        <div style="text-align: center; margin-top: 10px;">
            <span style="background: #e74c3c; color: white; padding: 5px 15px; 
                        border-radius: 20px; font-size: 12px; font-weight: bold;
                        text-transform: uppercase;">
                日志数量: {len(lines)} / {self.max_lines}
            </span>
        </div>
        '''
        
        return html_content
    
    def update_metrics(self, episode, total_reward=None, avg_reward=None, loss=None, hit_rate=None):
        """
        更新训练指标图表
        
        参数:
            episode: 当前回合数
            total_reward: 回合总奖励
            avg_reward: 回合平均奖励
            loss: 损失值
            hit_rate: 命中率 (0-1之间的值)
        """
        if self.viz is None:
            return
            
        try:
            # 更新数据
            if total_reward is not None:
                self.episode_data['total_rewards'].append(total_reward)
                self.viz.line(
                    X=np.array([episode]),
                    Y=np.array([total_reward]),
                    win=self.total_reward_win,
                    update='append',
                    env=self.env
                )
                
            if avg_reward is not None:
                self.episode_data['average_rewards'].append(avg_reward)
                self.viz.line(
                    X=np.array([episode]),
                    Y=np.array([avg_reward]),
                    win=self.avg_reward_win,
                    update='append',
                    env=self.env
                )
                
            if loss is not None:
                self.episode_data['losses'].append(loss)
                self.viz.line(
                    X=np.array([episode]),
                    Y=np.array([loss]),
                    win=self.loss_win,
                    update='append',
                    env=self.env
                )
                
            if hit_rate is not None:
                self.episode_data['hit_rates'].append(hit_rate)
                self.viz.line(
                    X=np.array([episode]),
                    Y=np.array([hit_rate]),
                    win=self.hit_rate_win,
                    update='append',
                    env=self.env
                )
                
        except Exception as e:
            print(f"VISDOM CHART UPDATE ERROR: {e}".upper())
    
    def log(self, message):
        """
        记录信息到训练监控面板，最新信息显示在顶部
        """
        if self.viz is None:
            print(message.upper())  # 控制台输出也改为大写
            return
            
        try:
            # 获取当前时间戳
            timestamp = time.strftime("%H:%M:%S")
            
            # 将消息转换为大写
            message_upper = message.upper()
            formatted_message = f"[{timestamp}] {message_upper}"
            
            # 将新日志添加到列表开头（最新在顶部）
            self.log_lines.insert(0, formatted_message)
            
            # 限制日志行数
            if len(self.log_lines) > self.max_lines:
                self.log_lines = self.log_lines[:self.max_lines]
            
            # 使用带样式的HTML更新整个窗口内容
            self.viz.text(
                self._get_log_html(self.log_lines, '训练监控'),
                win=self.train_win_id,
                env=self.env
            )
                
        except Exception as e:
            print(f"VISDOM LOG ERROR: {e}".upper())

    def log_attack(self, message):
        """
        记录信息到攻击状态面板，最新信息显示在顶部
        """
        if self.viz is None:
            print(f"ATTACK: {message.upper()}")  # 控制台输出也改为大写
            return
            
        try:
            # 获取当前时间戳
            timestamp = time.strftime("%H:%M:%S")
            
            # 将消息转换为大写
            message_upper = message.upper()
            formatted_message = f"[{timestamp}] {message_upper}"
            
            # 将新日志添加到列表开头（最新在顶部）
            self.attack_lines.insert(0, formatted_message)
            
            # 限制日志行数
            if len(self.attack_lines) > self.max_lines:
                self.attack_lines = self.attack_lines[:self.max_lines]
            
            # 使用带样式的HTML更新整个窗口内容
            self.viz.text(
                self._get_log_html(self.attack_lines, '攻击状态'),
                win=self.attack_win_id,
                env=self.env
            )
                
        except Exception as e:
            print(f"VISDOM ATTACK LOG ERROR: {e}".upper())
    
    def log_stats(self, message):
        """
        记录信息到回合统计面板，最新信息显示在顶部
        """
        if self.viz is None:
            print(f"STATS: {message.upper()}")  # 控制台输出也改为大写
            return
            
        try:
            # 获取当前时间戳
            timestamp = time.strftime("%H:%M:%S")
            
            # 将消息转换为大写
            message_upper = message.upper()
            formatted_message = f"[{timestamp}] {message_upper}"
            
            # 将新日志添加到列表开头（最新在顶部）
            self.stats_lines.insert(0, formatted_message)
            
            # 限制日志行数
            if len(self.stats_lines) > self.max_lines:
                self.stats_lines = self.stats_lines[:self.max_lines]
            
            # 使用带样式的HTML更新整个窗口内容
            self.viz.text(
                self._get_log_html(self.stats_lines, '回合统计'),
                win=self.stats_win_id,
                env=self.env
            )
                
        except Exception as e:
            print(f"VISDOM STATS LOG ERROR: {e}".upper())
    
    def get_metrics_summary(self):
        """
        获取当前指标统计摘要
        """
        summary = {}
        for key, values in self.episode_data.items():
            if values:
                summary[f'last_{key}'] = values[-1]
                summary[f'avg_{key}'] = np.mean(values)
                summary[f'max_{key}'] = np.max(values)
                summary[f'min_{key}'] = np.min(values)
            else:
                summary[f'last_{key}'] = 0
                summary[f'avg_{key}'] = 0
                summary[f'max_{key}'] = 0
                summary[f'min_{key}'] = 0
        return summary