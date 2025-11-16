/**
 * 主应用程序
 */
class SnakeGameApp {
    constructor() {
        this.renderer = new GameRenderer(document.getElementById('gameCanvas'));
        this.updateInterval = 300; // 更新间隔（毫秒）
        this.init();
    }

    init() {
        this.startUpdates();
    }

    startUpdates() {
        // 立即更新一次
        this.updateAll();

        // 定时更新
        setInterval(() => this.updateAll(), this.updateInterval);
    }

    async updateAll() {
        await Promise.all([
            this.fetchBattlefield(),
            this.fetchStatus(),
            this.fetchLeaderboard()
        ]);
    }

    async fetchBattlefield() {
        try {
            const response = await fetch('/battle/observer/battlefield');
            const data = await response.json();
            
            // 调试信息
            const aliveSnakes = data.snakes.filter(s => s.status === 1 && s.body.length > 0);
            const deadSnakes = data.snakes.filter(s => s.status === 0);
            
            if (aliveSnakes.length > 0) {
                console.log(`✅ 回合 ${data.round_num}: ${aliveSnakes.length} 条存活的蛇`);
                aliveSnakes.forEach((snake, i) => {
                    console.log(`  🐍 蛇${snake.player_id}: 位置(${snake.body[0].x},${snake.body[0].y}) 长度${snake.length}`);
                });
                
                // 显示第一条蛇的位置
                const firstSnake = aliveSnakes[0];
                const snakeLocationEl = document.getElementById('snake-location');
                const snakePosEl = document.getElementById('snake-pos');
                if (snakeLocationEl && snakePosEl) {
                    snakeLocationEl.style.display = 'inline-block';
                    snakePosEl.textContent = `(${firstSnake.body[0].x}, ${firstSnake.body[0].y})`;
                }
            } else {
                // 没有存活的蛇，隐藏位置
                const snakeLocationEl = document.getElementById('snake-location');
                if (snakeLocationEl) {
                    snakeLocationEl.style.display = 'none';
                }
            }
            if (deadSnakes.length > 0 && data.round_num % 50 === 0) {
                console.log(`💀 ${deadSnakes.length} 条蛇死亡，等待复活...`);
            }
            
            this.renderer.render(data);
        } catch (error) {
            console.error('获取战场信息失败:', error);
        }
    }

    async fetchStatus() {
        try {
            const response = await fetch('/battle/status');
            const data = await response.json();
            
            document.getElementById('round').textContent = data.current_round;
            document.getElementById('players').textContent = data.total_players;
            document.getElementById('alive').textContent = data.alive_players;
            document.getElementById('props').textContent = data.prop_count;
        } catch (error) {
            console.error('获取状态失败:', error);
        }
    }

    async fetchLeaderboard() {
        try {
            const response = await fetch('/battle/leaderboard');
            const data = await response.json();
            this.updateLeaderboard(data);
        } catch (error) {
            console.error('获取排行榜失败:', error);
        }
    }

    updateLeaderboard(leaderboard) {
        const container = document.getElementById('leaderboard');
        
        if (!leaderboard || leaderboard.length === 0) {
            container.innerHTML = '<p style="text-align: center; color: #999;">暂无玩家</p>';
            return;
        }

        container.innerHTML = leaderboard.map((player, index) => {
            const rank = index + 1;
            const rankClass = rank <= 3 ? `rank-${rank}` : '';
            const statusClass = player.status === '存活' ? 'alive' : 'dead';
            
            // 同时显示名称和ID
            let displayText;
            if (player.player_name) {
                // 有名称：显示 "名称 (ID)"
                displayText = `${player.player_name} <span class="player-id-num">(${player.player_id})</span>`;
            } else {
                // 无名称：显示 "Player ID"
                displayText = `Player ${player.player_id}`;
            }
            
            return `
                <div class="leaderboard-item ${rankClass}">
                    <div>
                        <span class="player-rank">#${rank}</span>
                        <span class="player-name">${displayText}</span>
                        <span class="status ${statusClass}">${player.status}</span>
                    </div>
                    <div class="player-stats">
                        <span class="stat">
                            得分: <span class="stat-value">${player.score.toFixed(1)}</span>
                        </span>
                        <span class="stat">
                            长度: <span class="stat-value">${player.length}</span>
                        </span>
                        <span class="stat">
                            最长: <span class="stat-value">${player.max_length || 5}</span>
                        </span>
                    </div>
                </div>
            `;
        }).join('');
    }
}

// 启动应用
new SnakeGameApp();

