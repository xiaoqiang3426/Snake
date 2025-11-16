# 🐍 贪吃蛇AI对战平台

> 从110节到656节的算法优化之旅 - 探索贪心、A*、BFS等经典算法的实战应用

[![Python](https://img.shields.io/badge/Python-3.7+-blue.svg)](https://www.python.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Stars](https://img.shields.io/github/stars/yourusername/snake-ai-battle)](https://github.com/yourusername/snake-ai-battle)

## 📖 项目简介

这是一个基于Python的贪吃蛇AI对战平台，支持多条AI蛇同时在线对战。项目从最初的110节，经过算法优化，最终达到了**656节**的惊人长度！

### 🎯 核心特性

- 🤖 **多种AI算法**：贪心、A*、BFS、动态规划
- 🎮 **实时对战**：支持多条蛇同时在线
- 📊 **可视化界面**：Web界面实时展示战况
- 📈 **性能优化**：从110节到656节的完整优化历程
- 📝 **详细文档**：包含完整的技术文章和算法讲解

---

## 🏆 成果展示

| AI版本 | 核心算法 | 最高长度 | 特点 |
|--------|---------|---------|------|
| 🥇 **蛇3 v2.1** | 贪心 + BFS空间检查 | **656节** | 简洁高效，峰值最高 |
| 🥈 **蛇4 v1.3** | A* + 动态权重 | **643节** | 功能全面，整体稳定 |
| 🥉 蛇2 v2.0 | 权重评估 | 277节 | 智能决策 |
| 4️⃣ 蛇1 v3.0 | A*寻路 | 未测试 | 精确路径 |

**提升幅度**：从110节（v1.0）到656节（v2.1），提升了**496%**！ 🚀

---

## 🚀 快速开始

### 环境要求

- Python 3.7+
- pip

### 安装依赖

```bash
pip install -r requirements.txt
```

### 启动服务器

```bash
python main.py
```

服务器将在 `http://localhost:8000` 启动

### 启动AI蛇

**蛇3（推荐）**：
```bash
python snake3_collector.py
```

**蛇4（推荐）**：
```bash
python snake4_collector.py
```

或使用快捷脚本：
```bash
# Windows
start_snake3.bat

# Linux/Mac
./start_snake3.sh
```

### 访问游戏界面

打开浏览器访问：`http://localhost:8000/static/index.html`

---

## 📊 算法对比

### 蛇3：贪心算法 + BFS空间检查

```python
# 核心思想：每步选择最接近目标的方向，但会检查是否有足够空间
def decide_move(self, battlefield):
    # 1. 找到最佳道具（权重 = 分值 / 距离^0.7）
    best_prop = self._find_best_prop(head, props)
    
    # 2. 贪心移动
    action = self._move_towards(head, best_prop, safe_actions)
    
    # 3. 空间检查（长蛇时）
    if snake_len >= 15:
        open_space = self._calculate_open_space(next_pos)
        if open_space < required_space:
            # 切换到开阔空间导航
            return self._navigate_to_open_space(safe_actions)
    
    return action
```

**特点**：
- ✅ 决策极快（1-5ms）
- ✅ 代码简洁（395行）
- ✅ 峰值最高（656节）
- ⚠️ 依赖地图环境

### 蛇4：A*寻路 + 动态权重评估

```python
# 核心思想：使用A*算法规划最优路径，动态调整策略
def decide_next_move(self, battlefield):
    # 1. 更新黑名单（5类完整）
    self.update_blacklist(battlefield)
    
    # 2. 主动攻击（长蛇≥30时）
    if snake_len >= 30:
        attack_action = self.check_aggressive_move(...)
        if attack_action:
            return attack_action
    
    # 3. A*寻路到前3优质道具
    for prop in top_3_props:
        action = self.astar_find_path(head, prop)
        if action and self.check_space_safety(action):
            return action
    
    # 4. 开阔空间导航
    return self._navigate_to_open_space(safe_actions)
```

**特点**：
- ✅ 功能全面（A*+黑名单+预测+攻击）
- ✅ 整体稳定（643节）
- ✅ 适应性强（全场景）
- ⚠️ 稍慢（3-15ms）

---

## 📁 项目结构

```
Snake-AI/
├── battlefield.py              # 战场逻辑
├── game_engine.py              # 游戏引擎
├── main.py                     # 主程序入口
├── models.py                   # 数据模型
├── config.json                 # 游戏配置
├── requirements.txt            # 依赖列表
│
├── snake3_collector.py         # 蛇3：贪心+BFS（656节）
├── snake4_collector.py         # 蛇4：A*+动态权重（643节）
├── snake2_collector.py         # 蛇2：权重评估（277节）
├── snake1_collector.py         # 蛇1：A*寻路
├── client_example.py           # 客户端示例
│
├── static/                     # Web前端
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   └── game-renderer.js
│
├── docs/                       # 文档
│   ├── 从贪吃蛇谈算法-技术文章.md
│   ├── 实战成绩总结.md
│   ├── 蛇3-空间优化v2.0.md
│   └── 蛇4-混合精英版说明.md
│
└── 文章配图/                   # 可视化图片
    ├── 图7-贪心算法追踪-完整对比.png
    └── 图9-A星搜索过程-完整对比.png
```

---

## 📖 技术文章

详细的算法讲解和优化历程，请查看：

- 📝 [《从贪吃蛇谈算法：从贪心到A*》](./从贪吃蛇谈算法-技术文章.md)
- 📊 [实战成绩总结](./实战成绩总结.md)
- 🐍 [蛇3空间优化详解](./蛇3-空间优化v2.0.md)
- 🔥 [蛇4混合精英版说明](./蛇4-混合精英版说明.md)

---

## 🎨 可视化展示

### 贪心算法追踪过程

![贪心算法](./文章配图/图7-贪心算法追踪-完整对比.png)

### A*搜索过程

![A*算法](./文章配图/图9-A星搜索过程-完整对比.png)

### 性能对比

![性能对比](./文章配图/图18-最高长度对比柱状图.png)

---

## 🔧 配置说明

编辑 `config.json` 自定义游戏参数：

```json
{
  "map_width": 300,              // 地图宽度
  "map_height": 300,             // 地图高度
  "round_interval_ms": 300,      // 回合间隔（毫秒）
  "initial_snake_length": 5,     // 初始蛇长度
  "prop_refresh_interval": 200,  // 道具刷新间隔（回合）
  "total_props": 50              // 地图道具总数
}
```

---

## 🤝 贡献指南

欢迎提交Issue和Pull Request！

1. Fork本仓库
2. 创建特性分支 (`git checkout -b feature/AmazingFeature`)
3. 提交更改 (`git commit -m 'Add some AmazingFeature'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 提交Pull Request

---

## 📄 许可证

本项目采用 MIT 许可证 - 查看 [LICENSE](LICENSE) 文件了解详情

---

## 🙏 致谢

- 感谢所有测试和反馈的朋友
- 灵感来源于经典贪吃蛇游戏
- 算法实现参考了多篇学术论文和技术文章

---

## 📞 联系方式

- 作者：[xiaoqiang.rao]
- 邮箱：[mail.ghost@foxmail.com]
- 博客：[your-blog.com]
- GitHub：[@xiaoqiang.rao](https://github.com/xiaoqiang3426)

---

## 🌟 Star History

如果这个项目对你有帮助，请给一个⭐️Star支持！

---

**最后更新**：2024-11-14  
**版本**：v2.1  
**状态**：✅ 稳定运行

