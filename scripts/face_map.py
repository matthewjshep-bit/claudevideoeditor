"""Per-second face positions for a video, using OpenCV YuNet. Writes JSON: [{t, faces:[{x,y,w,h}]}] in frame fractions.
usage: face_map.py video.mp4 out.json [--fps 1] [--region x,y,w,h]   (region in pixels restricts detection, e.g. a PiP)"""
import sys, json, argparse, subprocess, os
import numpy as np, cv2
ap=argparse.ArgumentParser(); ap.add_argument('video'); ap.add_argument('out'); ap.add_argument('--fps',type=float,default=1.0)
a=ap.parse_args()
W=int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=width','-of','csv=p=0',a.video]).decode().strip().split(',')[0])
H=int(subprocess.check_output(['ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=height','-of','csv=p=0',a.video]).decode().strip().split(',')[0])
sw,sh=640,int(640*H/W)
model=os.path.expanduser('~/models/yunet/face_detection_yunet_2023mar.onnx')
det=cv2.FaceDetectorYN.create(model,'',(sw,sh),score_threshold=0.7,nms_threshold=0.3,top_k=50)
p=subprocess.Popen(['ffmpeg','-loglevel','error','-i',a.video,'-vf',f'fps={a.fps},scale={sw}:{sh}','-f','rawvideo','-pix_fmt','bgr24','-'],stdout=subprocess.PIPE)
out=[]; n=0; fb=sw*sh*3
while True:
    buf=p.stdout.read(fb)
    if len(buf)<fb: break
    img=np.frombuffer(buf,np.uint8).reshape(sh,sw,3)
    _,faces=det.detect(img)
    fl=[]
    if faces is not None:
        for f in faces:
            x,y,w,h,score=f[0],f[1],f[2],f[3],f[-1]
            if w*h < (sw*sh)*0.002: continue   # ignore tiny detections (e.g. in a picture-in-picture is still kept if > 0.2% of frame)
            fl.append(dict(x=round(float(x)/sw,4),y=round(float(y)/sh,4),w=round(float(w)/sw,4),h=round(float(h)/sh,4),score=round(float(score),3)))
    out.append(dict(t=round(n/a.fps,3),faces=fl)); n+=1
json.dump(out,open(a.out,'w'))
have=sum(1 for o in out if o['faces'])
print(f'{len(out)} samples, {have} with a face, written {a.out}')
