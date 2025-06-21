# ui/widgets.py

import pyqtgraph as pg
from pyqtgraph.Qt import QtCore, QtGui

class CandlestickItem(pg.GraphicsObject):
    """自定义K线图元"""
    def __init__(self, data):
        super().__init__()
        self.data = data  # data format: (x, open, high, low, close)
        self.picture = QtGui.QPicture()
        self.generatePicture()

    def generatePicture(self):
        p = QtGui.QPainter(self.picture)
        # 设定K线宽度，可根据需要调整
        w = 0.4 
        for (x, o, h, l, c) in self.data:
            # 绘制影线
            p.setPen(pg.mkPen('k'))
            p.drawLine(QtCore.QPointF(x, l), QtCore.QPointF(x, h))
            
            # 绘制实体
            # 阳线（收盘 > 开盘）为红色，阴线为绿色
            brush = pg.mkBrush('r' if c > o else 'g') 
            p.setBrush(brush)
            # 边框颜色与实体颜色一致，视觉效果更好
            p.setPen(pg.mkPen(brush.color()))
            p.drawRect(QtCore.QRectF(x - w, o, w * 2, c - o))
        p.end()

    def paint(self, p, *args):
        p.drawPicture(0, 0, self.picture)

    def boundingRect(self):
        # 返回图元的边界矩形，用于重绘和交互
        return QtCore.QRectF(self.picture.boundingRect())

class DateAxis(pg.AxisItem):
    """自定义日期坐标轴"""
    def __init__(self, dates, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.dates = dates
        # 旋转刻度标签以避免重叠
        self.setTickFont(QtGui.QFont("Arial", 8))
        self.setStyle(tickTextOffset = 10)

    def tickStrings(self, values, scale, spacing):
        strings = []
        if not values:
            return []
        
        try:
            # 根据当前视图范围决定日期格式
            v_min, v_max = self.axis.vb.viewRange()[0]
            span = v_max - v_min
        except Exception:
            # 如果获取视图范围失败，使用默认值
            span = len(self.dates) if self.dates is not None else 0

        if span > 365 * 2: fmt = '%Y'          # 跨度大于2年，显示年份
        elif span > 30 * 6: fmt = '%Y-%m'     # 跨度大于半年，显示年-月
        else: fmt = '%m-%d'                   # 否则，显示月-日
        
        for v in values:
            v_int = int(v)
            if self.dates is not None and 0 <= v_int < len(self.dates):
                strings.append(self.dates.iloc[v_int].strftime(fmt))
            else:
                strings.append('')
        return strings