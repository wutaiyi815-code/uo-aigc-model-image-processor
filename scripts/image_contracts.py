"""Image request and composition contracts for the UO apparel runner."""
from pathlib import Path
import re
from PIL import Image

def generation_body(model, prompt, urls, quality="xhigh", resolution="4K"):
    body={"model":model,"prompt":prompt,"n":1,"image_urls":urls}
    if model in {"gpt-image-2.5-sunburst","gpt-image-2.5-flare"}:
        if quality != "high":
            raise ValueError("Normal GPT-Image-2.5 fixes quality at high; resolve the explicit model/quality choice before submission")
        body.update(size="3:4",resolution=resolution,quality=quality)
    elif model.startswith("gpt-image-2.5-") and model.endswith(("-vip","-official")):
        pixels={"1K":"768x1024","2K":"1536x2048","4K":"2448x3264"}
        size=pixels[resolution]
        w,h=map(int,size.split("x"))
        if max(w,h)>3840 or w%16 or h%16 or not 655360<=w*h<=8294400:
            raise ValueError("Dimensions exceed OpenAI native image edge/pixel limits")
        body.update(size=size,quality=quality)
    elif model == "gpt-image-2-vip":
        if quality not in {"low","medium","high"}:
            raise ValueError("GPT-Image-2-VIP does not document xhigh; resolve the model/quality choice")
        body.update(size="3:4",resolution=resolution,quality=quality,response_format="url")
    else:
        body.update(size="3:4",metadata={"resolution":resolution})
    return body

def crop_base(source, output, box):
    if not box or len(box)!=4:
        raise ValueError("crop_base needs an explicitly reviewed pixel crop_box [left,top,right,bottom]")
    with Image.open(source) as im:
        x1,y1,x2,y2=map(int,box)
        if not (0<=x1<x2<=im.width and 0<=y1<y2<=im.height):
            raise ValueError("crop_box is outside the source image")
        im.convert("RGB").crop((x1,y1,x2,y2)).save(output)
    return str(output)

def validate_composition_plan(steps, request_text=""):
    cropped={}; dressed={}; saw_half=False
    for i,s in enumerate(steps,1):
        kind=s.get("kind");key=s.get("sets");source=s.get("refs_from");scope=s.get("target_scope")
        if kind=="angle_side":
            prompt=s.get("prompt","").lower()
            if not any(t in prompt for t in ["three-quarter","three quarter","3/4","四分之三"]):
                raise ValueError(f"Step {i}: side requests require an explicit three-quarter view")
            positive=re.sub(r"(?:\bno\b|\bnot\b|\bnever\b|\bavoid\b|不要|不得)[^.。\n]*", "", prompt)
            if re.search(r"(?:true|strict|pure)\s+(?:90.degree\s+)?(?:side.)?profile",positive):
                raise ValueError(f"Step {i}: pure profile conflicts with the three-quarter side contract")
        if "半身" in str(s.get("name",s.get("output_name",""))) and scope not in {"upper_body","lower_body"}:
            raise ValueError(f"Step {i}: half-body step requires product-relative target_scope")
        has_crop=bool(s.get("base_crop_verified")) or cropped.get(source,False)
        has_dressed=dressed.get(source,False)
        if kind=="crop_base":
            if not s.get("intermediate") or not s.get("crop_box"):
                raise ValueError("crop_base must be intermediate and have crop_box")
            has_crop=True
        if kind=="try_on" and scope in {"upper_body","lower_body"}:
            saw_half=True
            if not has_crop:raise ValueError(f"Step {i}: half-body try-on requires a verified cropped base")
            if s.get("same_model_full_body") and not s.get("pose_variation"):
                raise ValueError(f"Step {i}: paired half/full images need a recorded half-body pose variation")
            has_dressed=True
        if scope in {"upper_body","lower_body"} and not s.get("intermediate"):
            saw_half=True
            if kind in {"crop","crop_base"} or not has_dressed:
                raise ValueError(f"Step {i}: final half-body image must come from crop-first try-on")
        if key:
            cropped[key]=has_crop;dressed[key]=has_dressed
    if "半身" in request_text and not saw_half:
        raise ValueError("Missing half-body request needs explicit crop-first custom_steps and target_scope")
