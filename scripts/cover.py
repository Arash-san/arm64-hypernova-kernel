"""Draw sixteen 4 KiB pages as a 64 KiB group. This is a size diagram."""
from art import Figure, WHITE, MUTED, BLUE, LILAC

f = Figure(600,BLUE)
f.rect(610,0,590,600,'url(#dots)')
f.header('OMARCHY  /  ARM64','KERNEL CONFIG  +  PATCH',BLUE)
f.label(45,207,'Hypernova',100,WHITE,800,space=-4)
f.label(53,272,'Linux kernel for ARM64',43,'#c8d5ec',500,space=-.8)
f.line(54,394,535,394)
f.label(54,445,'DESIGN GOAL',20,LILAC,700,mono=True,space=2)
f.label(50,509,'Fewer long pauses',45,WHITE,700,space=-1)
f.label(54,554,'Keep the desktop responsive under load',25,MUTED)
f.add('''<defs>
<linearGradient id="chip" x1="0" y1="0" x2="1" y2="1">
  <stop stop-color="#8bf7fa"/><stop offset=".48" stop-color="#73a7ff"/><stop offset="1" stop-color="#a090ff"/>
</linearGradient>
<linearGradient id="under" x1="0" y1="0" x2="1" y2=".5">
  <stop stop-color="#16458b"/><stop offset="1" stop-color="#3c2983"/>
</linearGradient></defs>''')


def diamond(x,y,size,fill,stroke,alpha=1):
    f.add(f'<path d="M{x} {y-size*.48} l{size} {size*.48} l{-size} {size*.48} l{-size} {-size*.48} Z" '
          f'stroke="{stroke}" fill="{fill}" opacity="{alpha}" stroke-width="2" stroke-linejoin="round"/>')


for k in range(6):
    diamond(886,438-k*8,238,'#111938','#7366cc',.24+k*.11)
diamond(886,375,244,'url(#under)',LILAC)
for i in range(4):
    for j in range(4):
        x,y = 886+(i-j)*62,124+(i+j)*29.76
        f.line(x,y+17,x,y+161,'#365580')
        f.dot(x,y+161,3,LILAC)
for i in range(4):
    for j in range(4):
        x,y = 886+(i-j)*62,124+(i+j)*29.76
        diamond(x,y+11,57,'#293e85','#789eff')
        diamond(x,y+6,57,'#354d97','#354d97')
        diamond(x,y,57,'url(#chip)','#b3e3ff')
        diamond(x,y,45,'none','#2a53be',.45)
        if i==3 or j==3:
            for p in range(1,9):
                f.line(x+(-1 if j==3 else 1)*6*p,y+28-2.88*p,
                       x+(-1 if j==3 else 1)*6*p,y+34-2.88*p,'#91d4ff',1)
f.save('hypernova')
