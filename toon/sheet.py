import sys, time
from PIL import Image
from kit import *
import cast
t=time.time()
H=cast.Rig("hum", cast.humayun_head, cast.humayun_body, cast.humayun_arm, shoulders=((-72,44),(74,44)), exprs=["neutral","shock","joy","angry","smug"])
N=cast.Rig("niz", cast.nizam_head, cast.nizam_body, cast.nizam_arm, shoulders=((-120,46),(122,46)), head_box=(-170,-320,170,100), body_box=(-200,-40,200,560), arm_box=(-80,-40,80,320), exprs=["neutral","shock","joy","blow","smug"])
A=cast.Rig("amir", cast.amir_head, cast.amir_body, None, head_box=(-180,-380,180,60), body_box=(-300,-40,300,620), exprs=["neutral","shock","angry"])
print("parts", time.time()-t)
cv=Image.new("RGBA",(2400,1500),C["cream"])
place(cv,H.body.blurred(0),M_T(260,540)@M_S(0.85))
H.draw(cv, M_T(260,540)@M_S(.85), dict(expr="neutral", arm_b=8, arm_f=-10))
for i,e in enumerate(["shock","joy","angry","smug"]):
    place(cv,H.heads[e],M_T(560+i*260,520)@M_S(1.0))
N.draw(cv, M_T(700,1000)@M_S(.8), dict(expr="joy", arm_b=20, arm_f=-30))
for i,e in enumerate(["shock","blow","smug"]):
    place(cv,N.heads[e],M_T(1060+i*280,1200)@M_S(.9))
A.draw(cv, M_T(1950,800)@M_S(.8), dict(expr="shock"))
place(cv,A.heads["angry"],M_T(2150,520)@M_S(.8))
place(cv,Part("mashk",(-260,-160,260,160),cast.mashk(1.0)),M_T(1900,1300)@M_S(.7))
cv.convert("RGB").save("out/design_sheet.png")
print("done", time.time()-t)
