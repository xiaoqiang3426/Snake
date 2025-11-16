/**
 * 游戏渲染器
 */
class GameRenderer {
    constructor(canvas) {
        this.canvas = canvas;
        this.ctx = canvas.getContext('2d');
        this.cellSize = 0;
        this.colors = [
            '#00FF00',  // 亮绿色（更明显）
            '#0000FF',  // 亮蓝色
            '#FF6600',  // 亮橙色
            '#FF00FF',  // 亮粉色
            '#FF0000',  // 亮红色
            '#00FFFF',  // 亮青色
            '#FFFF00',  // 亮黄色
            '#FF1493',  // 深粉色
        ];
    }

    /**
     * 渲染战场
     */
    render(battlefieldData) {
        if (!battlefieldData) return;

        const { width, height, snakes, props } = battlefieldData;

        // 计算单元格大小（确保至少3像素，最大4像素更清晰）
        const maxWidth = this.canvas.parentElement.clientWidth - 40;
        const maxHeight = window.innerHeight - 300;
        this.cellSize = Math.max(3, Math.min(maxWidth / width, maxHeight / height, 4));

        // 设置 canvas 大小
        this.canvas.width = width * this.cellSize;
        this.canvas.height = height * this.cellSize;
        
        // 调试信息
        console.log(`📐 Canvas大小: ${this.canvas.width}x${this.canvas.height}px (格子:${width}x${height}, 单元:${this.cellSize}px)`);

        // 清空画布
        this.ctx.fillStyle = '#f8f9fa';
        this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);

        // 绘制网格
        this.drawGrid(width, height);

        // 绘制道具
        if (props) {
            props.forEach(prop => this.drawProp(prop));
        }

        // 绘制蛇
        if (snakes) {
            let drawnCount = 0;
            let firstAliveSnake = null;
            snakes.forEach((snake, index) => {
                if (snake.status === 1 && snake.body && snake.body.length > 0) {
                    this.drawSnake(snake, index);
                    drawnCount++;
                    if (!firstAliveSnake) {
                        firstAliveSnake = snake;
                    }
                }
            });
            // 调试信息和高亮
            if (drawnCount > 0) {
                console.log(`✅ 已绘制 ${drawnCount} 条蛇`);
                
                // 在第一条蛇周围画一个黄色标记圈
                if (firstAliveSnake && firstAliveSnake.body.length > 0) {
                    const head = firstAliveSnake.body[0];
                    const x = head.x * this.cellSize;
                    const y = head.y * this.cellSize;
                    
                    // 画1个黄色实心圆标记蛇的位置
                    this.ctx.fillStyle = '#FFD700';  // 金黄色
                    this.ctx.globalAlpha = 0.5;      // 半透明，不遮挡内容
                    this.ctx.beginPath();
                    this.ctx.arc(x + this.cellSize/2, y + this.cellSize/2, this.cellSize * 5, 0, Math.PI * 2);
                    this.ctx.fill();
                    this.ctx.globalAlpha = 1.0;
                    
                    console.log(`🎯 蛇位置已标记：(${head.x}, ${head.y}) 像素坐标(${x.toFixed(0)}, ${y.toFixed(0)})`);
                    console.log(`📍 在Canvas的 ${(x/this.canvas.width*100).toFixed(0)}%宽, ${(y/this.canvas.height*100).toFixed(0)}%高 处`);
                }
            }
        }
    }

    /**
     * 绘制网格
     */
    drawGrid(width, height) {
        this.ctx.strokeStyle = '#e0e0e0';
        this.ctx.lineWidth = 0.5;

        // 绘制竖线
        for (let x = 0; x <= width; x++) {
            this.ctx.beginPath();
            this.ctx.moveTo(x * this.cellSize, 0);
            this.ctx.lineTo(x * this.cellSize, height * this.cellSize);
            this.ctx.stroke();
        }

        // 绘制横线
        for (let y = 0; y <= height; y++) {
            this.ctx.beginPath();
            this.ctx.moveTo(0, y * this.cellSize);
            this.ctx.lineTo(width * this.cellSize, y * this.cellSize);
            this.ctx.stroke();
        }
    }

    /**
     * 绘制道具
     */
    drawProp(prop) {
        const x = prop.coordinate.x * this.cellSize;
        const y = prop.coordinate.y * this.cellSize;
        const size = this.cellSize * 0.9;
        const radius = 3;

        // 根据分数选择颜色（红橙黄绿蓝渐变）
        let colorStart, colorEnd;
        if (prop.score === 2) {
            colorStart = '#FF4444';  // 红色
            colorEnd = '#FF6B6B';
        } else if (prop.score === 4) {
            colorStart = '#FF8C00';  // 橙色
            colorEnd = '#FFA500';
        } else if (prop.score === 6) {
            colorStart = '#FFD700';  // 黄色
            colorEnd = '#FFED4E';
        } else if (prop.score === 8) {
            colorStart = '#32CD32';  // 绿色
            colorEnd = '#7FFF00';
        } else {  // 10分
            colorStart = '#1E90FF';  // 蓝色
            colorEnd = '#4169E1';
        }

        // 绘制渐变圆角矩形
        const propGradient = this.ctx.createLinearGradient(
            x + (this.cellSize - size) / 2, 
            y + (this.cellSize - size) / 2,
            x + (this.cellSize - size) / 2 + size, 
            y + (this.cellSize - size) / 2 + size
        );
        propGradient.addColorStop(0, colorStart);
        propGradient.addColorStop(1, colorEnd);
        
        this.ctx.fillStyle = propGradient;
        this.roundRect(x + (this.cellSize - size) / 2, y + (this.cellSize - size) / 2, size, size, radius);
        this.ctx.fill();

        // 绘制高光
        const highlightGradient = this.ctx.createLinearGradient(x, y, x + size, y + size);
        highlightGradient.addColorStop(0, 'rgba(255, 255, 255, 0.4)');
        highlightGradient.addColorStop(1, 'rgba(255, 255, 255, 0)');
        this.ctx.fillStyle = highlightGradient;
        this.roundRect(x + (this.cellSize - size) / 2, y + (this.cellSize - size) / 2, size, size, radius);
        this.ctx.fill();

        // 绘制边框
        this.ctx.strokeStyle = colorStart;
        this.ctx.lineWidth = 1;
        this.roundRect(x + (this.cellSize - size) / 2, y + (this.cellSize - size) / 2, size, size, radius);
        this.ctx.stroke();

        // 绘制分数文本
        if (this.cellSize >= 12) {
            this.ctx.fillStyle = '#fff';
            this.ctx.font = `bold ${Math.floor(this.cellSize * 0.4)}px Arial`;
            this.ctx.textAlign = 'center';
            this.ctx.textBaseline = 'middle';
            this.ctx.shadowColor = 'rgba(0, 0, 0, 0.5)';
            this.ctx.shadowBlur = 2;
            this.ctx.fillText(prop.score, x + this.cellSize / 2, y + this.cellSize / 2);
            this.ctx.shadowBlur = 0;
        }
    }

    /**
     * 绘制蛇
     */
    drawSnake(snake, colorIndex) {
        if (!snake.body || snake.body.length === 0) return;

        const color = this.colors[colorIndex % this.colors.length];
        const size = this.cellSize * 0.9;
        const radius = 3;

        // 绘制身体
        for (let i = 1; i < snake.body.length; i++) {
            const segment = snake.body[i];
            const x = segment.x * this.cellSize;
            const y = segment.y * this.cellSize;

            // 渐变色（从头到尾）
            const alpha = 1 - (i / snake.body.length) * 0.3;
            const gradient = this.ctx.createLinearGradient(x, y, x + this.cellSize, y + this.cellSize);
            gradient.addColorStop(0, this.adjustColorAlpha(color, alpha));
            gradient.addColorStop(1, this.adjustColorAlpha(this.lightenColor(color, -20), alpha));
            
            this.ctx.fillStyle = gradient;
            this.roundRect(x + (this.cellSize - size) / 2, y + (this.cellSize - size) / 2, size, size, radius);
            this.ctx.fill();

            // 身体边框
            this.ctx.strokeStyle = `rgba(255, 255, 255, ${alpha * 0.5})`;
            this.ctx.lineWidth = 1;
            this.roundRect(x + (this.cellSize - size) / 2, y + (this.cellSize - size) / 2, size, size, radius);
            this.ctx.stroke();
        }

        // 绘制头部（更大）
        const head = snake.body[0];
        const headX = head.x * this.cellSize;
        const headY = head.y * this.cellSize;
        const headSize = this.cellSize * 0.95;

        // 头部渐变
        const headGradient = this.ctx.createRadialGradient(
            headX + this.cellSize / 2, headY + this.cellSize / 2, 0,
            headX + this.cellSize / 2, headY + this.cellSize / 2, headSize / 2
        );
        headGradient.addColorStop(0, this.lightenColor(color, 20));
        headGradient.addColorStop(1, color);
        
        this.ctx.fillStyle = headGradient;
        this.roundRect(headX + (this.cellSize - headSize) / 2, headY + (this.cellSize - headSize) / 2, 
                      headSize, headSize, radius);
        this.ctx.fill();

        // 头部边框
        this.ctx.strokeStyle = this.lightenColor(color, -30);
        this.ctx.lineWidth = 2;
        this.roundRect(headX + (this.cellSize - headSize) / 2, headY + (this.cellSize - headSize) / 2, 
                      headSize, headSize, radius);
        this.ctx.stroke();

        // 绘制眼睛
        if (this.cellSize >= 8) {
            const eyeSize = Math.max(2, this.cellSize * 0.15);
            const eyeOffset = this.cellSize * 0.25;
            
            this.ctx.fillStyle = '#fff';
            this.ctx.beginPath();
            this.ctx.arc(headX + this.cellSize / 2 - eyeOffset, headY + this.cellSize / 2 - eyeOffset, 
                        eyeSize, 0, Math.PI * 2);
            this.ctx.fill();
            this.ctx.beginPath();
            this.ctx.arc(headX + this.cellSize / 2 + eyeOffset, headY + this.cellSize / 2 - eyeOffset, 
                        eyeSize, 0, Math.PI * 2);
            this.ctx.fill();

            // 瞳孔
            this.ctx.fillStyle = '#000';
            const pupilSize = eyeSize * 0.6;
            this.ctx.beginPath();
            this.ctx.arc(headX + this.cellSize / 2 - eyeOffset, headY + this.cellSize / 2 - eyeOffset, 
                        pupilSize, 0, Math.PI * 2);
            this.ctx.fill();
            this.ctx.beginPath();
            this.ctx.arc(headX + this.cellSize / 2 + eyeOffset, headY + this.cellSize / 2 - eyeOffset, 
                        pupilSize, 0, Math.PI * 2);
            this.ctx.fill();
        }
    }

    /**
     * 绘制圆角矩形
     */
    roundRect(x, y, width, height, radius) {
        this.ctx.beginPath();
        this.ctx.moveTo(x + radius, y);
        this.ctx.lineTo(x + width - radius, y);
        this.ctx.quadraticCurveTo(x + width, y, x + width, y + radius);
        this.ctx.lineTo(x + width, y + height - radius);
        this.ctx.quadraticCurveTo(x + width, y + height, x + width - radius, y + height);
        this.ctx.lineTo(x + radius, y + height);
        this.ctx.quadraticCurveTo(x, y + height, x, y + height - radius);
        this.ctx.lineTo(x, y + radius);
        this.ctx.quadraticCurveTo(x, y, x + radius, y);
        this.ctx.closePath();
    }

    /**
     * 调整颜色亮度
     */
    lightenColor(color, percent) {
        const num = parseInt(color.replace("#",""), 16);
        const amt = Math.round(2.55 * percent);
        const R = (num >> 16) + amt;
        const G = (num >> 8 & 0x00FF) + amt;
        const B = (num & 0x0000FF) + amt;
        return "#" + (0x1000000 + (R<255?R<1?0:R:255)*0x10000 +
            (G<255?G<1?0:G:255)*0x100 + (B<255?B<1?0:B:255))
            .toString(16).slice(1);
    }

    /**
     * 调整颜色透明度
     */
    adjustColorAlpha(color, alpha) {
        const num = parseInt(color.replace("#",""), 16);
        const R = num >> 16;
        const G = num >> 8 & 0x00FF;
        const B = num & 0x0000FF;
        return `rgba(${R}, ${G}, ${B}, ${alpha})`;
    }
}

