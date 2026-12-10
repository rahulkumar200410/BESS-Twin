from PIL import Image, ImageDraw, ImageFont
import subprocess, textwrap
F="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"; FB="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
def font(s,b=False): return ImageFont.truetype(FB if b else F,s)
def card(name,lines):
    im=Image.new("RGB",(1280,720),(8,24,48)); d=ImageDraw.Draw(im)
    d.rectangle([0,0,1280,10],fill=(24,119,242))
    y=170
    for txt,sz,b,col in lines:
        for ln in textwrap.wrap(txt,int(2000/sz)):
            w=d.textlength(ln,font=font(sz,b)); d.text(((1280-w)/2,y),ln,font=font(sz,b),fill=col); y+=int(sz*1.45)
        y+=14
    im.save(name)
W=(235,242,255); M=(150,180,220); B=(90,170,255)
card("intro.png",[("BESS-Twin",64,True,W),("Reusable digital platform for designing a battery energy system",30,False,W),
 ("Tata Elxsi TELIPORT Season 4 · Case Study 2 · Team BESS TWIN, NIT Raipur",24,False,M),
 ("Screen recording of the live Studio and 3D Lab. Every result shown is a simulation; bench measurements are the next step.",22,False,B)])
card("end.png",[("Try it yourself",54,True,W),("rahulkumar200410.github.io/BESS-Twin/studio.html#tour",30,False,B),
 ("640 designs searched → 7 within budget, no hard failure → 0 meet every target",24,False,W),
 ("Next: build R-B, measure the cooling loop, calibrate, re-run every verdict",24,False,W),
 ("Arthav · Rahul Kumar Sao · Samiksha Sahu — NIT Raipur",22,False,M)])
CAP=[(0,17.5,"The question: can a 4S5P drone module finish its mission on a 40 °C day, cells below 60 °C, within ₹19,000?"),
(17.5,32.5,"Target finder: 640 designs searched → 7 within budget with no hard failure → 0 meet every selected target."),
(32.5,47.5,"R-B, the closest design: simulated hottest cell 58.19 °C, only 1.81 °C headroom against the 3 °C target."),
(47.5,62.5,"Same pack at end of life on a 40 °C day: thermal cutoff at 314.75 s, before the 480 s mission minimum."),
(62.5,77.5,"The fix: an ageing-aware firmware derate lowers burst current step by step as the pack ages."),
(77.5,92.5,"Stress tests: one open cell in a parallel group, an ageing path, and a ±20 % sweep of every assumption."),
(92.5,107.5,"Evidence: every number is tagged datasheet, calculated, assumed or design, and linked to its source."),
(107.5,122,"Change product, ambient or battery age and every verdict re-runs. Add your own cell or mission too.")]
LCAP=[(0,14,"3D Lab: each cell of R-B coloured by its simulated temperature through the 40 °C mission."),
(14,30,"Exploded view: cells, Cu-Ni busbar, cold plates under and over, low-loss BMS. Simulation, not measurement.")]
def cap(name,txt,w):
    im=Image.new("RGBA",(w,78),(0,0,0,0)); d=ImageDraw.Draw(im); d.rounded_rectangle([0,0,w-1,77],12,fill=(6,18,38,225),outline=(24,119,242,255),width=2)
    y=10
    for ln in textwrap.wrap(txt,int(w/11.2))[:2]: d.text((16,y),ln,font=font(20),fill=W); y+=29
    im.save(name)
for i,(a,b,t) in enumerate(CAP): cap(f"c{i}.png",t,830)
for i,(a,b,t) in enumerate(LCAP): cap(f"l{i}.png",t,1000)
def seg(src,ss,dur,caps,prefix,x,y,out):
    inp=["-ss",str(ss),"-t",str(dur),"-i",src]; flt="[0:v]fps=30,format=yuv420p[v0]"; last="v0"
    for i,(a,b,_) in enumerate(caps):
        inp+=["-i",f"{prefix}{i}.png"]; flt+=f";[{last}][{i+1}:v]overlay={x}:{y}:enable='between(t,{a},{b})'[v{i+1}]"; last=f"v{i+1}"
    subprocess.run(["ffmpeg","-v","error","-y",*inp,"-filter_complex",flt,"-map",f"[{last}]","-c:v","libx264","-preset","veryfast","-crf","23","-pix_fmt","yuv420p",out],check=True)
seg("tour.webm",0,122,CAP,"c",18,624,"s_tour.mp4")
seg("lab.webm",5,30,LCAP,"l",140,630,"s_lab.mp4")
for n in ["intro","end"]:
    subprocess.run(["ffmpeg","-v","error","-y","-loop","1","-t","6","-i",f"{n}.png","-vf","fps=30,format=yuv420p,fade=in:0:15,fade=out:st=5.5:d=0.5","-c:v","libx264","-preset","veryfast","-crf","20",f"s_{n}.mp4"],check=True)
open("list.txt","w").write("".join(f"file 's_{n}.mp4'\n" for n in ["intro","tour","lab","end"]))
subprocess.run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i","list.txt","-f","lavfi","-i","anullsrc=r=48000:cl=stereo","-shortest","-c:v","copy","-c:a","aac","-b:a","96k","BESS-Twin_demo_screen.mp4"],check=True)
