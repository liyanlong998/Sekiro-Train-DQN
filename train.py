
import time
import torch
import numpy as np


from user_keys import key_check
import auto_keys
from model import DQN
from blood import HealthBarAnalyzer
from screen_capture import grab_screen
from game import game_screen
from restart import restart
from visdom_plotter import VisdomPlotter
from Rewards import RewardSystem


'''
训练暂停/继续
'''
def pause_game(paused):
    keys = key_check()
    if 'T' in keys:
        if paused:
            paused = False
            print('start game')
            time.sleep(1)
        else:
            paused = True
            print('pause game')
            time.sleep(1)
    if paused:
        print('paused')
        while True:
            keys = key_check()
            # pauses game and can get annoying.
            if 'T' in keys:
                if paused:
                    paused = False
                    print('start game')
                    time.sleep(1)
                    break
                else:
                    paused = True
                    time.sleep(1)
    return paused


'''
血量计算
'''
analyzer = HealthBarAnalyzer()


'''
动作空间,需要和神经网络输出节点数量保持一致
'''
def take_action(action):
    if action == 0:   # j
        auto_keys.attack()
    elif action == 1:   # k
        auto_keys.jump()
    elif action == 2:   # m
        auto_keys.defense()
    elif action == 3:   # r
        auto_keys.dodge()



#模型保存路径
DQN_model_path = "model_gpu"
DQN_log_path = "logs_gpu/"

#状态空间窗口
WIDTH = 128
HEIGHT = 128
window_size = (700,300,1200,950)

#动作空间
action_size = 4

#训练回合
EPISODES = 3000
#训练批次
big_BATCH_SIZE = 16
#每50步更新一次目标模型
UPDATE_STEP = 50

#记录模型的训练次数
num_step = 0

boss_first_death = False
         

if __name__ == '__main__':

    plotter = VisdomPlotter(env_name= 'main')
    agent = DQN(WIDTH, HEIGHT, action_size, DQN_model_path, DQN_log_path)
    reward_system = RewardSystem(plotter) 
    reward_system.reset2()

    paused = True
    paused = pause_game(paused)
    plotter.log(f"训练开始, 总回合数: {EPISODES}, 批次大小: {big_BATCH_SIZE}")

    for episode in range(EPISODES):
         
         # 重置回合状态
         reward_system.reset1()
         target_step = 0    #每一个回合所用的步数
         done = 0
         total_loss = 0 
         total_reward = 0 

         #获取当前状态
         state = game_screen(window_size, WIDTH, HEIGHT)
         #原始灰度图numpy数组(128,128) → 转换为PyTorch张量 → 转换为float类型 → 移动到指定设备
         state = torch.from_numpy(state).to(dtype=torch.float).to(agent.device)
         #添加批次维度(128,128) → (16, 1, 128, 128)
         state = state.unsqueeze(0).unsqueeze(0)

         #获取当前血量
         lang_health, boss_health = analyzer.calculate_health()
         dot1_count, dot2_count = analyzer.analyze_dots()


         while True:
             paused = pause_game(paused)
             if paused:
                time.sleep(0.1)
                continue 

             # 在循环开始时记录时间
             loop_start = time.time()
             target_step += 1
             
             #动作选择
             action = agent.choose_action(state)
             take_action(action)

             # 等待状态稳定
             time.sleep(0.55)
             
             #下一个状态
             next_state = game_screen(window_size, WIDTH, HEIGHT)
             next_state = torch.from_numpy(next_state).to(dtype=torch.float).to(agent.device)
             next_state = next_state.unsqueeze(0).unsqueeze(0)

             #下一个状态血量
             next_lang_health, next_boss_health = analyzer.calculate_health()
             next_dot1_count, next_dot2_count = analyzer.analyze_dots()


             #获取动作奖励
             reward, done, current_attack_success, current_attack_damage, emergence_break = reward_system.judge(boss_health, next_boss_health, 
                                                                                                                lang_health, next_lang_health, 
                                                                                                                action, dot1_count, dot2_count, 
                                                                                                                next_dot1_count, next_dot2_count,target_step)

            
             #数据储存,移除批次
             state_cpu = state.squeeze(0).cpu().numpy()
             next_state_cpu = next_state.squeeze(0).cpu().numpy()
             agent.store_data(state_cpu, action, reward, next_state_cpu, done)
             
             #用于可视化
             current_loss = 0
             #检查经验缓冲区的经验样本数是否大于批次数量，如果大于批次数量，训练可以开始更新，全局训练次数开始计数

             if len(agent.replay_buffer) > big_BATCH_SIZE:
                num_step += 1
                #用于可视化，但不影响训练
                current_loss = agent.train()
             
             #全局训练步数每50回合训练一次
             if num_step  % UPDATE_STEP == 0:
                agent.update_target()

             loop_time = time.time() - loop_start
             
             plotter.log(f'训练步数: {num_step} | 回合数: {episode} | 回合步数： {target_step} | 动作: {action} | 动作奖励: {reward} | BOSS: {boss_health} -> {next_boss_health} | lang: {lang_health} -> {next_lang_health} | loss: {current_loss:.4f}  | Loop time: {loop_time:.4f}s')


             state = next_state
             lang_health = next_lang_health
             boss_health = next_boss_health
             dot1_count = next_dot1_count  
             dot2_count = next_dot2_count  

             total_reward += reward
             total_loss += current_loss

             hit_rate, avg_damage = reward_system.get_attack_efficiency()

             if done == 1:
                reward_system.reset1()
                plotter.log("------------------------------------------------------------------------------------------------------------------------------------------------------------")
                break
             if emergence_break == 100:
                plotter.log("------------------------------------------------------------------------------------------------------------------------------------------------------------")
                reward_system.reset2()
                agent.save_model()
                paused = True
                break 
             
         avg_loss = total_loss / target_step if target_step > 0 else 0
         avg_reward = total_reward / target_step if target_step > 0 else 0

         plotter.update_metrics(episode,total_reward,avg_reward,avg_loss,hit_rate)

        #每30个回合保存一次模型
         if episode % 30 == 0:
            agent.save_model()
        
         plotter.log_stats( f"回合总结,训练步数: {num_step} | 回合数: {episode} | 回合步数: {target_step} | 命中率: {hit_rate:.1f}% | 平均伤害: {avg_damage:.1f}")

         #每回合的结算
         plotter.log_stats( f"回合总结,训练步数: {num_step} | 回合数: {episode} | 回合步数: {target_step} | "f"总奖励: {total_reward} | 平均奖励: {avg_reward:.4f} | 平均损失: {avg_loss:.4f}")
         plotter.log_stats("------------------------------------------------------------------------------------------------------------------------------------------------------------")
         restart()
         
