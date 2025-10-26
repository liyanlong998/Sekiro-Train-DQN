

class RewardSystem:
    def __init__(self, plotter=None):

        # Visdom记录器
        self.plotter = plotter      

        #前次动作状态（历史状态，跨多次judge）
        self.last_attack_successful = False
        self.last_attack_damage = 0
        self.last_defense_successful = False  
        self.last_jump_successful = False
        self.last_dodge_successful = False

        #游戏状态
        self.emergence_break = 0
        self.boss_first_death = False
             
        #储存之前的动作编号
        self.recent_actions = []

        
        #动作名称映射
        self.action_name = {0: "攻击",1: "跳跃", 2: "防御", 3: "闪避"} 

        #攻击统计
        self.attack_count = 0
        self.attack_effective_count = 0
        self.attack_total_damage = 0

        #奖励
        self.action_rewards = {

            # 角色死亡，游戏结束
            'death_penalty': 0,  # -20

            # 掉血惩罚
            'self_damage_penalty': 0,     #自己掉血-8，自己和boss一起掉血-5

            # 攻击奖励&惩罚
            'attack_success_reward': 0,        # 6  攻击成功
            'attack_ineffective_penalty': 0,   #-1  无效攻击

            # 攻击+动作连招奖励
            'attack_dodge_combo': 0,     # 5   有额外加成
            'attack_defense_combo': 0,    # 6  有额外加成
            'attack_jump_combo': 0,       # 4  有额外加成

            #特殊攻击
            'jump_attack': 0,             #4
            
            # 动作奖励
            'defense': 0,    #基础2，有连招4，自己掉血-4
            'dodge': 0,      #基础2，有连招3，自己掉血-3
            'jump': 0,       #基础1，有连招2，自己掉血-1

            # 动作+攻击连招奖励
            'dodge_attack_combo': 0,      # 7
            'defense_attack_combo': 0,    # 8
            'jump_attack_combo': 0,       # 6


             # boss击杀奖励
            'boss_kill_reward': 0,    # 5,20,40,50
            }
        
    def update_recent_actions(self, action):
        """更新最近动作记录"""
        self.recent_actions.append(action)
        if len(self.recent_actions) > 5:  # 保持最近5个动作
                    self.recent_actions.pop(0)

    def calculate_boss_kill_reward(self):
        """计算BOSS击杀奖励"""
        if not self.recent_actions:
            self.action_rewards['boss_kill_reward'] = 5
            return 5
        
        # 检查最近5个动作中的攻击次数
        recent_attacks = sum(1 for action in self.recent_actions[-5:] if action == 0)
            
        # 基础奖励5 + 攻击次数×系数，但有上限
        reward = min(5 + recent_attacks * 15, 50)  
        self.action_rewards['boss_kill_reward'] = reward
        return reward
    

    def judge(self, boss_health, next_boss_health, 
              lang_health, next_lang_health, 
              action, dot1_count, dot2_count, 
              next_dot1_count, next_dot2_count,target_step):
        """主奖励判断函数"""

        self.current_step = target_step

        self.update_recent_actions(action)

        for key in self.action_rewards:
            self.action_rewards[key] = 0

        # 重置当前动作的临时状态（因为每次judge都是新的一次判断）
        current_attack_success = False
        current_attack_damage = 0
        current_dodge_successful = False
        current_defense_successful = False
        current_jump_successful = False
            
        # 检查血量变化
        health_change = lang_health - next_lang_health
        boss_health_change = boss_health - next_boss_health

        '''
        死亡判定
        '''
        if lang_health != 0 and next_lang_health <= 0:     
            reward = -10
            done = 1
            self.plotter.log_stats(f"回合步数: {self.current_step} | 角色死亡, 游戏结束")
            return reward, done, False, 0 ,self.emergence_break
        
        elif next_dot2_count!= 0 and next_dot1_count == 0 and not self.boss_first_death:
            done = 0
            self.boss_first_death = True
            reward = self.calculate_boss_kill_reward()
            self.plotter.log_stats(f"回合步数: {self.current_step} | BOSS死亡,第一次BOSS死亡")
            return reward, done, False, 0 ,self.emergence_break
        
        elif  next_lang_health!= 0 and next_dot2_count == 0 and self.boss_first_death:
            done = 0
            self.boss_first_death = False
            self.emergence_break = 100  # 触发紧急中断
            reward = self.calculate_boss_kill_reward()
            self.plotter.log_stats(f"回合步数: {self.current_step} | BOSS死亡,第二次BOSS死亡,触发紧急中断")
            return reward, done, False, 0 ,self.emergence_break
        
        elif next_boss_health == 0 and next_lang_health == 0 and boss_health == 0 and lang_health == 0:
            reward = 0
            done = 0
            self.emergence_break = 100  # 触发紧急中断
            self.plotter.log_stats(f"回合步数: {self.current_step} | 人物死亡没有重生，游戏场景可能已变！")
            return reward, done, False, 0 ,self.emergence_break   
        
        else:
            # 自身掉血惩罚
            if health_change > 5 :  
                if boss_health_change == 0:
                    self.action_rewards['self_damage_penalty'] = -8  
                else:
                    self.action_rewards['self_damage_penalty'] = -5   
                    self.plotter.log_attack( f"回合步数: {self.current_step} | 同时掉血！ 自身掉血: {health_change}, BOSS掉血: {boss_health_change}")
            
            # 攻击动作处理
            if action == 0:
                self.attack_count += 1          #统计攻击次数
                if boss_health_change >= 2:
                    self.action_rewards['attack_success_reward'] = 6 
                    current_attack_success = True                      # 标记攻击成功
                    current_attack_damage = boss_health_change         # 记录伤害
                    self.attack_effective_count += 1                   # 统计有效攻击次数
                    self.attack_total_damage += boss_health_change     # 统计总伤害
                    self.plotter.log_attack(f"回合步数: {self.current_step} | 攻击成功！ BOSS掉血: {boss_health} -> {next_boss_health}, 伤害: {boss_health_change}")

                    # 连招判断：动作→攻击
                    if self.last_dodge_successful and self.recent_actions[-2] == 3 :
                        self.action_rewards['dodge_attack_combo'] = 7
                        self.plotter.log_attack(f"回合步数: {self.current_step} | 闪避+攻击")
                    
                    if self.last_defense_successful and self.recent_actions[-2] == 2 :
                        self.action_rewards['defense_attack_combo'] = 8
                        self.plotter.log_attack(f"回合步数: {self.current_step} | 防御+攻击")
                    
                    if self.last_jump_successful and self.recent_actions[-2] == 1 :
                        self.action_rewards['jump_attack_combo'] = 6
                        self.plotter.log_attack(f"回合步数: {self.current_step} | 跳跃+攻击")
            
                else:
                    self.action_rewards['attack_ineffective_penalty'] = -1 
                    self.plotter.log_attack(f"回合步数: {self.current_step} | 无效攻击")
                    pass

            # 其他动作处理
            elif action in [1, 2, 3]:
                # 设置当前动作的成功状态
                if action == 2 :            # 防御
                    if health_change < 2:  
                        self.action_rewards['defense'] = 2 
                        current_defense_successful = True
                        if self.last_attack_successful:
                            self.action_rewards['attack_defense_combo'] = 6
                            self.plotter.log_attack(f"回合步数: {self.current_step} | 攻击+防御")
                    else:  
                        self.action_rewards['defense'] = -1
                    

                elif action == 3 :        # 闪避
                    if health_change < 2:  
                        self.action_rewards['dodge'] = 2 
                        current_dodge_successful = True
                        if self.last_attack_successful:
                            self.action_rewards['attack_dodge_combo'] = 5
                            self.plotter.log_attack(f"回合步数: {self.current_step} | 攻击+闪避")
                    else:  
                        self.action_rewards['dodge'] = -1
                    

                elif action == 1 :        # 跳跃
                    if health_change < 2:   
                        self.action_rewards['jump'] = 1 
                        current_jump_successful = True
                        if self.last_attack_successful:
                            self.action_rewards['attack_jump_combo'] = 4
                            self.plotter.log_attack(f"回合步数: {self.current_step} | 攻击+跳跃")
                            if boss_health_change >= 2:
                                self.action_rewards['jump_attack'] = 4
                                self.plotter.log_attack(f"回合步数: {self.current_step} | 踩头杀")
                    else:  
                        self.action_rewards['jump'] = -0.5 

                    
            total_reward = sum(self.action_rewards.values())
            done = 0
            
             # 更新状态
            self.last_attack_successful = current_attack_success
            self.last_attack_damage = current_attack_damage
            self.last_dodge_successful = current_dodge_successful
            self.last_defense_successful = current_defense_successful
            self.last_jump_successful = current_jump_successful

            return total_reward, done, current_attack_success, current_attack_damage ,self.emergence_break
    def reset1(self):
        """重置奖励系统状态"""
        self.last_attack_successful = False
        self.last_attack_damage = 0
        self.last_dodge_successful = False
        self.last_defense_successful = False
        self.last_jump_successful = False
        self.emergence_break = 0
        self.recent_actions = []

        # 重置攻击统计
        self.attack_count = 0
        self.attack_effective_count = 0
        self.attack_total_damage = 0
        # 重置所有奖励值
        for key in self.action_rewards:
            self.action_rewards[key] = 0

    def reset2(self):
        """重置奖励系统状态"""
        self.last_attack_successful = False
        self.last_attack_damage = 0
        self.last_dodge_successful = False
        self.last_defense_successful = False
        self.last_jump_successful = False
        self.emergence_break = 0
        self.recent_actions = []
        self.boss_first_death = False

        # 重置攻击统计
        self.attack_count = 0
        self.attack_effective_count = 0
        self.attack_total_damage = 0
        # 重置所有奖励值
        for key in self.action_rewards:
            self.action_rewards[key] = 0

    def get_attack_efficiency (self):
        if self.attack_count == 0 or self.attack_effective_count == 0 :
            return 0.0, 0.0
        else:
            hit_rate =  (self.attack_effective_count / self.attack_count) * 100
            avg_damage = self.attack_total_damage / self.attack_effective_count
            return hit_rate,avg_damage
    
































