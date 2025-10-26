import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.nn.init as init
import random
from collections import deque
import numpy as np
import math
import cv2



#经验回放缓冲区大小
REPLAY_SIZE = 2000
#训练批次大小
BATCH_SIZE = 16
#折扣因子
GAMMA = 0.9


'''
图像处理神经网络
卷积+池化
输入：游戏截屏的高度、游戏截屏的宽度、动作空间
输出: 动作Q值
'''
class NET(nn.Module):
    def __init__(self, observation_height, observation_width, action_space) -> None:
        super(NET, self).__init__()
        #状态维度（像素总数）
        self.state_dim = observation_width * observation_height
        #状态宽度
        self.state_w = observation_width
        #状态高度
        self.state_h = observation_height
        #动作空间大小，也是输出层神经元数量
        self.action_dim = action_space

        #卷积部分
        self.conv_net = nn.Sequential( 
            #第一层卷积：输入1通道（灰度图），输出32通道，5*5卷积核，保持尺寸不变
            #输入(1, height, width)
            nn.Conv2d(1, 32, kernel_size=[5,5],stride=1,padding='same'), 
            #激活函数
            nn.ReLU(),  
            #最大池化：2*2窗口，步长为2（尺寸减半）
            nn.MaxPool2d(kernel_size=2, stride=2),
            #经过一层卷积+池化：(32, height/2, width/2)


            #第二层卷积：输入32通道，输出64通道，5*5卷积核
            nn.Conv2d(32, 64, kernel_size=[5,5],stride=1,padding='same'), 
            #激活函数
            nn.ReLU(),
            #最大池化：尺寸再次减半
            nn.MaxPool2d(kernel_size=2, stride=2),
        )

        net_output_size = int((self.state_w/4) * (self.state_h/4) * 64)

        self.fc_net = nn.Sequential(
            nn.Linear(net_output_size, 512),
            nn.ReLU(),
            
            nn.Linear(512, 256),
            nn.ReLU(),
            
            nn.Linear(256, self.action_dim)
        )

    def forward(self,x):
        x = self.conv_net(x)
        x = x.view(x.size(0), -1)
        x = self.fc_net(x)
        return x
    
    



class DQN(object):
    def __init__(self,observation_height, observation_width, action_space, model_file,log_file):
        
        self.model_file = model_file
        #检测可用设备
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"使用设备: {self.device}")
        #创建目标网络（用于计算目标Q值）
        self.target_net = NET(observation_height,observation_width,action_space)
        self.target_net.to(self.device)
        
        #创建评估网络（用于选择动作和训练）
        self.eval_net = NET(observation_height,observation_width,action_space)
        self.eval_net.to(self.device)
        
        #创建经验回放缓冲区（储存游戏经验）
        self.replay_buffer = deque()
        
        #创建优化器，更新网络参数
        self.optimizer = torch.optim.Adam(self.eval_net.parameters(), lr=0.001)
        #定义损失函数
        self.loss = nn.MSELoss()
        #保存动作空间
        self.action_dim = action_space
        
        #用于epsilon的衰减计数
        self.sample_count = 0
        self.epsilon_start = 0.95 # e-greedy策略中初始epsilon
        self.epsilon_end = 0.01 # e-greedy策略中的终止epsilon
        self.epsilon_decay = 10000 # e-greedy策略中epsilon的衰减率


    '''
    选择动作，已修改
    '''
    def choose_action(self, state):

        self.sample_count += 1
        self.epsilon = self.epsilon_end + (self.epsilon_start - self.epsilon_end) * \
            math.exp(-1. * self.sample_count / self.epsilon_decay) 
        if self.sample_count % 100 == 0:
            print(f'探索率：{self.epsilon:.4f}')
        
        if random.random() > self.epsilon:
            with torch.no_grad():
                # 使用评估网络计算当前状态的Q值
                # [16, 1, 128, 128] → [16, 5] → 16个批次5个Q值
                Q_value = self.eval_net(state)
                action = Q_value.max(1)[1].item()  

                return action  
        else :
            action = random.randrange(self.action_dim)
            return action


    #储存动作经验元组
    def store_data(self, state, action, reward, next_state, done):

        if state.shape != (1, 128, 128):
            print(f"警告: 状态形状异常: {state.shape}")
        # 创建动作的one-hot编码，记录要储存的动作位置
        one_hot_action = np.zeros(self.action_dim)
        one_hot_action[action] = 1

        # 将经验元组存入回放缓冲区
        self.replay_buffer.append((state, one_hot_action, reward, next_state, done))
        # 如果缓冲区超过最大容量，移除最旧的经验
        if len(self.replay_buffer) > REPLAY_SIZE:
            self.replay_buffer.popleft()

    def train(self):
        try:

            #从经验回放区随机采样一个小批次
            minibatch = random.sample(self.replay_buffer, BATCH_SIZE)

            # 将采样的经验分解并转换为numpy数组
            state_batch = np.array([data[0] for data in minibatch])
            action_batch = np.array([data[1] for data in minibatch])
            reward_batch = np.array([data[2] for data in minibatch])
            next_state_batch = np.array([data[3] for data in minibatch])
            done_batch = np.array([data[4] for data in minibatch])

            # 一次性转换为张量，提高效率
            state_batch_tensor = torch.tensor(state_batch, dtype=torch.float32).to(self.device)
            action_batch_tensor = torch.tensor(action_batch, dtype=torch.float32).to(self.device)
            reward_batch_tensor = torch.tensor(reward_batch, dtype=torch.float32).to(self.device)
            next_state_batch_tensor = torch.tensor(next_state_batch, dtype=torch.float32).to(self.device)
            done_batch_tensor = torch.tensor(done_batch, dtype=torch.float32).to(self.device)

            # 初始化目标Q值列表
            y_batch = []
            # 使用目标网络计算下一个状态的Q值，最终形状为(16,5)
            Q_value_batch = self.target_net(next_state_batch_tensor)

            #遍历批次中的每一个样本
            for i in range(0, BATCH_SIZE):
                #获取当前样本的终止标志
                done = done_batch_tensor[i]
                #检查终止状态
                if done:
                    #如果done=1,目标Q值直接等于立即奖励reward_batch[i]
                    y_batch.append(reward_batch_tensor[i])
                else:
                    #如果不是终止状态，使用Berman方程计算目标Q值
                    y_batch.append(reward_batch_tensor[i] + GAMMA * torch.max(Q_value_batch[i]))

            # 用评估网络计算所有可能动作的Q值
            Q_eval = self.eval_net(state_batch_tensor)
            # 前面动作为转换为了one-hot编码，相乘之后，得到对应动作得Q值
            Q_action = torch.sum(Q_eval * action_batch_tensor, dim=1)
            # Q值转换为张量
            y_batch_tensor = torch.stack(y_batch).to(self.device)
            # 计算损失
            loss = self.loss(Q_action, y_batch_tensor)
            # 梯度清零
            self.optimizer.zero_grad()
            # 反向传播
            loss:torch.Tensor
            loss.backward()
            #更新网络
            self.optimizer.step()
            
            # 返回损失值用于可视化
            return loss.item()
        except Exception as e:
            print(f"训练过程: {e}")
            return 0.0  


    #保存模型
    def save_model(self):
        torch.save(self.target_net.state_dict(), self.model_file)
    
    #更新目标网络
    def update_target(self):
        self.target_net.load_state_dict(self.eval_net.state_dict())


