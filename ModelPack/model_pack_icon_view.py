"""Optional icon grid, with layout-aware hover expansion."""
from PySide6 import QtCore, QtGui, QtWidgets
from maya import cmds

OPTION='ModelPack_IconGridView'

class IconView(QtCore.QObject):
    def __init__(self,window):
        super().__init__(window)
        self.window=window
        self.enabled=False
        self.hovered=None
        self.motions={}
        self.levels={}
        self.arranging=False
        from model_pack_tool_icons import icon
        self.switch=QtWidgets.QToolButton(window._title_bar)
        self.switch.setObjectName('modelPackGridView')
        self.switch.setIcon(icon('_grid_view'))
        self.switch.setIconSize(QtCore.QSize(18,18))
        self.switch.setFixedSize(24,24)
        self.switch.setCheckable(True)
        self.switch.setFocusPolicy(QtCore.Qt.NoFocus)
        self.switch.setToolTip('Вид кнопок: список / сетка иконок')
        bar=window._title_bar.layout()
        bar.insertWidget(max(1,bar.count()-3),self.switch)
        self.switch.toggled.connect(self.set_enabled)
        for button in window._customize.buttons.values():
            button.installEventFilter(self)
        self.set_enabled(bool(cmds.optionVar(q=OPTION)) if cmds.optionVar(exists=OPTION) else False)

    def set_enabled(self,enabled):
        self.enabled=enabled
        self.switch.setChecked(enabled)
        self.hovered=None
        for motion in self.motions.values():motion.stop()
        self.motions.clear()
        self.levels.clear()
        for button in self.window._customize.buttons.values():
            button.setProperty('iconGrid',enabled)
            button.setProperty('iconGridHover',False)
            if enabled:
                button.setMinimumSize(0,0)
                button.setMaximumSize(16777215,16777215)
                button.setSizePolicy(QtWidgets.QSizePolicy.Ignored,QtWidgets.QSizePolicy.Ignored)
            else:
                button.setMinimumSize(100,34)
                button.setMaximumSize(16777215,16777215)
                button.setSizePolicy(QtWidgets.QSizePolicy.Minimum,QtWidgets.QSizePolicy.Fixed)
            button.update()
        for _,body in self.window.tool_groups.values():
            body.installEventFilter(self)
            body.layout().setEnabled(not enabled)
            if not enabled:
                body.setMinimumHeight(0);body.setMaximumHeight(16777215)
            body.setProperty('gridColumns',5 if enabled else 2)
            body.layout().setAlignment(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter if enabled else QtCore.Qt.Alignment())
            for col in range(8):
                body.layout().setColumnStretch(col,0 if enabled else (1 if col<2 else 0))
                body.layout().setColumnMinimumWidth(col,50 if enabled and col<5 else 0)
        self.window._customize.render(self.window._customize.order,animate=False)
        self.arrange()
        cmds.optionVar(intValue=(OPTION,int(enabled)))

    def arrange(self):
        if not self.enabled or self.arranging or getattr(self.window,'_layout_animating',False):return
        self.arranging=True
        try:
            for name,(head,body) in self.window.tool_groups.items():
                grid=body.layout()
                widgets=[grid.itemAt(i).widget() for i in range(grid.count())]
                if not widgets:continue
                rows=(len(widgets)+4)//5
                gap=5
                edge=min(50,max(38,(body.width()-4*gap)//5))
                pitch=edge+gap
                width=5*pitch-gap
                span=rows*pitch-gap
                height=max(span+14,head.minimumHeight(),head.fontMetrics().horizontalAdvance(head.text().split('   · ')[0])+70 if rows>1 else 0)
                height=max(height,getattr(body,'_drag_min_height',0))
                body.setFixedHeight(height)
                weights=[self.levels.get(widget,0.) for widget in widgets]
                for i,widget in enumerate(widgets):
                    row,col=divmod(i,5)
                    level=weights[i]
                    left=col*pitch;right=left+edge
                    top=(height-span)//2+row*pitch;bottom=top+edge
                    grow=round(7*level)
                    l= min(left,grow) if col==0 else grow
                    r= min(width-right,grow) if col==4 else grow
                    if col==0:r+=grow-l
                    if col==4:l+=grow-r
                    up=down=grow
                    bends=[0.,0.,0.,0.]
                    for j,v in enumerate(weights):
                        if not v or i==j:continue
                        dy,dx=j//5-row,j%5-col
                        if max(abs(dx),abs(dy))!=1:continue
                        if dy!=0:
                            if dy<0:up-=round((6 if dx==0 else 3)*v)
                            else:down-=round((6 if dx==0 else 3)*v)
                        if dy==0:
                            push=round(v*(12 if j%5 in (0,4) else 6))
                            if dx<0:l-=push
                            else:r-=push
                        for k,(sx,sy) in enumerate(((-1,-1),(1,-1),(1,1),(-1,1))):
                            if dx==sx and dy==sy:bends[k]+=5*v
                            elif dx==sx and not dy or dy==sy and not dx:bends[k]+=2*v
                    widget._lens=(level,bends)
                    widget.setGeometry(left-l,top-up,right-left+l+r,bottom-top+up+down)
                    widget.update()
        finally:self.arranging=False

    def animate(self,button,hover):
        previous=self.motions.pop(button,None)
        if previous:previous.stop();previous.deleteLater()
        button.setProperty('iconGridHover',hover)
        motion=QtCore.QVariantAnimation(button)
        motion.setDuration(190)
        motion.setStartValue(self.levels.get(button,0.))
        motion.setEndValue(1. if hover else 0.)
        motion.setEasingCurve(QtCore.QEasingCurve.OutCubic)
        def frame(value):
            self.levels[button]=float(value)
            self.arrange()
        motion.valueChanged.connect(frame)
        self.motions[button]=motion
        motion.start()
        button.update()

    def eventFilter(self,button,event):
        if self.enabled:
            if button in [body for _,body in self.window.tool_groups.values()]:
                if event.type() in (QtCore.QEvent.Resize,QtCore.QEvent.Show):self.arrange()
                return False
            if self.window._customize.drag_source is not None:return False
            if event.type()==QtCore.QEvent.Enter:
                if self.hovered is not None and self.hovered is not button:self.animate(self.hovered,False)
                self.hovered=button
                self.animate(button,True)
            elif event.type()==QtCore.QEvent.Leave:
                if self.hovered is button:self.hovered=None
                self.animate(button,False)
        return False

def paint_icon(button):
    from model_pack_theme import chamfer_path
    from model_pack_tool_icons import tool_pixmap,mix
    painter=QtGui.QPainter(button)
    painter.setRenderHint(QtGui.QPainter.Antialiasing)
    parent=button.parentWidget()
    hue=QtGui.QColor(parent.property('sectionColor') or '#779786')
    hover=bool(button.property('iconGridHover'))
    rect=QtCore.QRectF(button.rect()).adjusted(.7,.7,-.7,-.7)
    level,bends=getattr(button,'_lens',(0.,[0.]*4))
    path=chamfer_path(rect,6,6)
    if level or any(bends):
        path=QtGui.QPainterPath()
        a,b,c,d=rect.getCoords()
        corners=[QtCore.QPointF(x-sx*v,y-sy*v) for (x,y,sx,sy),v in
                 zip(((a,b,-1,-1),(c,b,1,-1),(c,d,1,1),(a,d,-1,1)),bends)]
        for k,corner in enumerate(corners):
            radius=(6 if k in (0,2) else 2)*(1-level)+17*level
            def toward(other):
                delta=other-corner
                return corner+delta*(radius/max(1.,QtCore.QLineF(corner,other).length()))
            start=toward(corners[k-1])
            end=toward(corners[(k+1)%4])
            if k:path.lineTo(start)
            else:path.moveTo(start)
            curve=.34+.66*level
            path.quadTo(corner*curve+(start+end)*((1-curve)/2),end)
        path.closeSubpath()
    fill=QtGui.QLinearGradient(rect.topLeft(),rect.bottomLeft())
    fill.setColorAt(0,mix('#34363b',hue,.18 if button.isChecked() else .07 if hover else 0))
    fill.setColorAt(1,QtGui.QColor('#2d2f33'))
    painter.fillPath(path,fill)
    painter.setPen(QtGui.QPen(hue if button.isChecked() else mix('#484b51',hue,.25*level),1))
    painter.drawPath(path)
    text=button.text()
    font=button.font();font.setPixelSize(10);font.setLetterSpacing(QtGui.QFont.AbsoluteSpacing,0)
    metrics=QtGui.QFontMetrics(font)
    multiline=metrics.horizontalAdvance(text)>button.width()-5 and ' ' in text
    if multiline:text=text.replace(' ',chr(10),1)
    if max(metrics.horizontalAdvance(t) for t in text.splitlines())>button.width()-4:
        font.setPixelSize(9)
    side=max(8,min(round(30+(1 if multiline else 7)*level),button.width()-10))
    size=QtCore.QSize(side,side)
    color=hue.name() if button.isChecked() else mix('#c3c6cb',hue,level).name() if button.isEnabled() else '#6b6e73'
    iy=round((button.height()-side)/2-(11 if multiline else 9)*level)
    bounds=QtCore.QRect((button.width()-side)//2,iy,side,side)
    if not button._paint_tool_motion(painter,bounds,color):
        pix=tool_pixmap(button.property('toolIcon'),color,size,button.devicePixelRatioF())
        painter.drawPixmap(bounds,pix)
    if level>.35:
        painter.setOpacity((level-.35)/.65)
        painter.setFont(font);painter.setPen(QtGui.QColor('#e5e7ea'))
        painter.drawText(QtCore.QRect(0,iy+side+2,button.width(),30),QtCore.Qt.AlignHCenter|QtCore.Qt.AlignTop,text)
    painter.end()
