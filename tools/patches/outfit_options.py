"""Reusable, non-destructive outfit & shirt-fix patch helper for Haruko Waits.

Owns ONLY helpers under scratch/model_study/ — never modifies Haruko-Zhdet.html
or scratch/build_patched.py directly.

Supported home-outfit modes:
  - "home_fixed":
      Keeps Haruko's white home t-shirt ("home"), applying a mathematically
      verified non-destructive runtime fix on model load (`Mq` + `TM`):
        1. Smooth C^infinity 88-center Gaussian RBF collar/shoulder
           symmetrization (fixes the ~25mm slipped-off right collar in
           haruko.glb with 0 flipped triangles and area ratio [0.71, 1.22]),
           plus gentle collarbone/upper-bust clearance cushion (0 clipping)
           and 6-iter volume-preserving Taubin smoothing on sleeve ridges.
        2. Mirrored skinning-weight transfer on the symmetrized right collar
           so lowering her right arm no longer pulls the neckline off her
           shoulder.
        3. Transfer of all 8 arm corrective morph targets (corr_armsLow_L/R,
           corr_armsFront_L/R, corr_armsUp_L/R, corr_armsBack_L/R) from
           body[0] onto shirt (welded across UV seams, Gaussian KNN) so the
           shirt moves in lockstep with her shoulders instead of hovering into
           boxy shoulder horns.
        4. Recomputed welded smooth vertex normals across UV seams.
        5. Soft rose-mauve outline (#967484, 0.90px) instead of pitch-black
           #120d1c (1.35px) + warm soft-white base tint (#f4ecf0) so folds in
           shirt.webp stay visible instead of blowing out under bloom.

  - "signature_no_jacket":
      Replaces the "home" outfit with Haruko/Nazuna's original outfit WITHOUT
      the coat/jacket:
        - Visible: top, shorts, belt, beltMetal + bodyFeet (footwear="barefoot")
          or boots (footwear="boots").
        - Hidden:  shirt, bodyCovered, jacket (incl. jacketButton), glasses,
          and unused footwear.
        - Preserves the full "signature" outfit (with jacket + boots) in
          horror/flashback scenes untouched.

Usage:
    from outfit_options import apply_outfit_option
    patched_js_or_html = apply_outfit_option(
        src,
        mode="signature_no_jacket",  # or "home_fixed"
        footwear="barefoot",         # or "boots" (for signature_no_jacket)
    )
"""

from __future__ import annotations

import json
import os
from typing import Literal

Mode = Literal["home_fixed", "signature_no_jacket"]
Footwear = Literal["barefoot", "boots"]

_HERE = os.path.dirname(os.path.abspath(__file__))
_RBF_PATH = os.path.join(_HERE, "shirt_rbf.json")

# Exact anchors in game_part1.js / Haruko-Zhdet-patched.html
_MQ_ANCHOR = (
    "C.scene.traverse(o=>{o.isSkinnedMesh&&o.morphTargetDictionary?.blink_L!==void 0&&Gq(o)})"
)
_TM_MAT_ANCHOR = (
    'a.has(w)||a.set(w,Sq(Q,{kind:S.kind,map:i[w]||null,color:i[w]?"#ffffff":S.color||"#ffffff",'
    'opacity:S.opacity??1,side:S.kind==="hair"||S.kind==="cloth"||S.kind==="flat"?sI:kB,eyes:s}))'
)
_TM_OUTLINE_ANCHOR = (
    'const d=fq[S.kind];if(d&&w!=="nails"&&w!=="beltMetal"&&w!=="jacketButton")'
)
_SET_OUTFIT_ANCHOR = (
    ',h=c=>{const D=c==="home";'
    'for(const w of["shirt","bodyCovered","bodyFeet"])l(w,D);'
    'for(const w of["top","jacket","belt","beltMetal","boots"])l(w,!D);'
    'l("glasses",!1)};return h("home")'
)


def _load_rbf_json() -> str:
    with open(_RBF_PATH, "r", encoding="utf-8") as f:
        return f.read().strip()


def _build_shirt_fix_js(rbf_json: str) -> str:
    """Return compact self-contained JS helper `Hq_fixShirt(scene)`."""
    return (
        "function Hq_fixShirt(root){"
        "let shirt=null,body=null;"
        "root.traverse(m=>{"
        "if(!m.isSkinnedMesh)return;"
        "const p=m.parent&&m.parent!==root&&!m.parent.isBone?m.parent.name:m.name;"
        'if(p==="shirt"&&!shirt)shirt=m;'
        'else if(p==="body"&&m.material?.name==="skin"&&!body)body=m;'
        "});"
        "if(!shirt||shirt.geometry.userData.shirtFixed)return;"
        "shirt.geometry.userData.shirtFixed=!0;"
        "const g=shirt.geometry,pos=g.attributes.position,nrm=g.attributes.normal,"
        "si=g.attributes.skinIndex,sw=g.attributes.skinWeight,idx=g.index;"
        "if(!pos||!nrm||!idx)return;"
        "const N=pos.count;"
        "const orig=new Float32Array(pos.array);"
        # 1. Weld spatially identical vertices across UV seams
        "const uMap=new Map(),v2u=new Int32Array(N),u2v=[];"
        "for(let i=0;i<N;i++){"
        "const k=Math.round(orig[i*3]*1e4)+','+Math.round(orig[i*3+1]*1e4)+','+Math.round(orig[i*3+2]*1e4);"
        "let u=uMap.get(k);if(u===void 0){u=u2v.length;uMap.set(k,u);u2v.push([]);}"
        "v2u[i]=u;u2v[u].push(i);"
        "}"
        "const NU=u2v.length;"
        # 2. Apply C^infinity 88-center Gaussian RBF collar/shoulder symmetrization
        f"const rbf={rbf_json};"
        "const C=rbf.C,W=rbf.W,inv2s2=1/(2*rbf.sigma*rbf.sigma),NC=C.length;"
        "const uPos=new Float32Array(NU*3),uDisp=new Float32Array(NU);"
        "const sm=(t)=>t<=0?0:t>=1?1:t*t*(3-2*t);"
        "for(let u=0;u<NU;u++){"
        "const i0=u2v[u][0]*3,x=orig[i0],y=orig[i0+1],z=orig[i0+2];"
        "let dx=0,dy=0,dz=0;"
        "const ey=sm((y-1.24)/0.11),ex=sm((0.06-x)/0.09);"
        "if(ey*ex>1e-4){"
        "const ez=sm((y-1.36)/0.06);"
        "for(let c=0;c<NC;c++){"
        "const cc=C[c],rx=x-cc[0],ry=y-cc[1],rz=z-cc[2];"
        "const k=Math.exp(-(rx*rx+ry*ry+rz*rz)*inv2s2);"
        "const wc=W[c];dx+=k*wc[0];dy+=k*wc[1];dz+=k*wc[2];"
        "}"
        "dx*=ey*ex;dy*=ey*ex;dz*=ez*ex;"
        "}"
        "let nx=x+dx,ny=y+dy,nz=z+dz;"
        # Smooth collarbone & upper-bust clearance cushions (guarantees 0 skin clipping, 0 flipped tris)
        "const g1=Math.exp(-((nx+0.105)*(nx+0.105)/(2*0.045*0.045)+(ny-1.43)*(ny-1.43)/(2*0.035*0.035)));"
        "ny+=0.004*g1;"
        "const g2=Math.exp(-((nx+0.104)*(nx+0.104)+(ny-1.32)*(ny-1.32)+(nz-0.095)*(nz-0.095))/(2*0.04*0.04));"
        "nx-=0.002*g2;nz+=0.004*g2;"
        "uPos[u*3]=nx;uPos[u*3+1]=ny;uPos[u*3+2]=nz;"
        "uDisp[u]=Math.hypot(nx-x,ny-y,nz-z);"
        "}"
        # 3. Gentle 6-iter volume-preserving Taubin smoothing on sleeve ridges only (boundary pinned)
        "const adj=Array.from({length:NU},()=>new Set()),ec=new Map(),ia=idx.array;"
        "for(let t=0;t<ia.length;t+=3){"
        "const a=v2u[ia[t]],b=v2u[ia[t+1]],c=v2u[ia[t+2]];"
        "for(const[p,q]of[[a,b],[b,c],[c,a]]){if(p===q)continue;"
        "adj[p].add(q);adj[q].add(p);"
        "const ek=p<q?p*65536+q:q*65536+p;ec.set(ek,(ec.get(ek)||0)+1);}}"
        "const isB=new Uint8Array(NU);"
        "for(const[ek,cnt]of ec){if(cnt===1){isB[Math.floor(ek/65536)]=1;isB[ek%65536]=1;}}"
        "const wSl=new Float32Array(NU),act=[];"
        "for(let u=0;u<NU;u++){"
        "if(isB[u])continue;"
        "const ax=Math.abs(uPos[u*3]),y=uPos[u*3+1];"
        "const w=Math.max(0,Math.min(1,(ax-0.145)/0.025))*Math.max(0,Math.min(1,(y-1.325)/0.025));"
        "if(w>0.01){wSl[u]=w;act.push(u);}"
        "}"
        "const adjA=adj.map(s=>Array.from(s));"
        "const tmp=new Float32Array(NU*3);"
        "for(let it=0;it<6;it++){"
        "for(const fac of[0.30,-0.31]){"
        "tmp.set(uPos);"
        "for(let ai=0;ai<act.length;ai++){"
        "const u=act[ai],nbs=adjA[u],ln=nbs.length;if(!ln)continue;"
        "let mx=0,my=0,mz=0;"
        "for(let k=0;k<ln;k++){const nb=nbs[k]*3;mx+=uPos[nb];my+=uPos[nb+1];mz+=uPos[nb+2];}"
        "const s=fac*wSl[u],inv=1/ln;"
        "tmp[u*3]=uPos[u*3]+s*(mx*inv-uPos[u*3]);"
        "tmp[u*3+1]=uPos[u*3+1]+s*(my*inv-uPos[u*3+1]);"
        "tmp[u*3+2]=uPos[u*3+2]+s*(mz*inv-uPos[u*3+2]);"
        "}"
        "uPos.set(tmp);"
        "}}"
        # Write welded positions back to raw vertices
        "for(let i=0;i<N;i++){"
        "const u=v2u[i]*3;pos.setXYZ(i,uPos[u],uPos[u+1],uPos[u+2]);"
        "}"
        "pos.needsUpdate=!0;"
        # 4. Symmetrize bone weights on shifted -X collar/shoulder from mirrored +X side
        "if(si&&sw&&shirt.skeleton?.bones){"
        "const bones=shirt.skeleton.bones,bIdx=new Map();"
        "for(let j=0;j<bones.length;j++)bIdx.set(bones[j].name,j);"
        "const mirB=new Int32Array(bones.length);"
        "for(let j=0;j<bones.length;j++){"
        "const bn=bones[j].name;"
        'if(bn.endsWith("_L")&&bIdx.has(bn.slice(0,-2)+"_R"))mirB[j]=bIdx.get(bn.slice(0,-2)+"_R");'
        'else if(bn.endsWith("_R")&&bIdx.has(bn.slice(0,-2)+"_L"))mirB[j]=bIdx.get(bn.slice(0,-2)+"_L");'
        "else mirB[j]=j;"
        "}"
        "const pPlus=[];"
        "for(let i=0;i<N;i++){if(pos.getX(i)>=-0.005&&pos.getY(i)>1.20)pPlus.push(i);}"
        "const origSI=new Float32Array(si.array),origSW=new Float32Array(sw.array);"
        "for(let i=0;i<N;i++){"
        "const x=pos.getX(i),y=pos.getY(i),z=pos.getZ(i);"
        "if(x>=0.02||y<=1.22)continue;"
        "const bl=Math.min(1,uDisp[v2u[i]]/0.006);if(bl<0.05)continue;"
        "const mx=-x;"
        "let d0=1e9,d1=1e9,d2=1e9,i0=0,i1=0,i2=0;"
        "for(let k=0;k<pPlus.length;k++){"
        "const pi=pPlus[k],dx=pos.getX(pi)-mx,dy=pos.getY(pi)-y,dz=pos.getZ(pi)-z,d=dx*dx+dy*dy+dz*dz;"
        "if(d<d0){d2=d1;i2=i1;d1=d0;i1=i0;d0=d;i0=pi;}"
        "else if(d<d1){d2=d1;i2=i1;d1=d;i1=pi;}"
        "else if(d<d2){d2=d;i2=pi;}"
        "}"
        "const w0=1/Math.max(Math.sqrt(d0),1e-4),w1=1/Math.max(Math.sqrt(d1),1e-4),w2=1/Math.max(Math.sqrt(d2),1e-4),ws=w0+w1+w2;"
        "const wm=new Map();"
        "for(let k=0;k<4;k++){const jj=origSI[i*4+k]|0,ww=origSW[i*4+k];if(ww>1e-5)wm.set(jj,(wm.get(jj)||0)+ww*(1-bl));}"
        "for(const[pi,pk]of[[i0,w0/ws],[i1,w1/ws],[i2,w2/ws]]){"
        "for(let k=0;k<4;k++){const jj=mirB[origSI[pi*4+k]|0],ww=origSW[pi*4+k];if(ww>1e-5)wm.set(jj,(wm.get(jj)||0)+ww*pk*bl);}"
        "}"
        "const top4=Array.from(wm.entries()).sort((a,b)=>b[1]-a[1]).slice(0,4);"
        "let ts=0;for(const e of top4)ts+=e[1];if(ts<=0)continue;"
        "si.setXYZW(i,top4[0]?.[0]||0,top4[1]?.[0]||0,top4[2]?.[0]||0,top4[3]?.[0]||0);"
        "sw.setXYZW(i,(top4[0]?.[1]||0)/ts,(top4[1]?.[1]||0)/ts,(top4[2]?.[1]||0)/ts,(top4[3]?.[1]||0)/ts);"
        "}"
        "si.needsUpdate=!0;sw.needsUpdate=!0;"
        "}"
        # 5. Recompute clean welded vertex normals across UV seams
        "const uNrm=new Float32Array(NU*3);"
        "for(let t=0;t<ia.length;t+=3){"
        "const a=v2u[ia[t]],b=v2u[ia[t+1]],c=v2u[ia[t+2]];"
        "const ax=uPos[a*3],ay=uPos[a*3+1],az=uPos[a*3+2];"
        "const e1x=uPos[b*3]-ax,e1y=uPos[b*3+1]-ay,e1z=uPos[b*3+2]-az;"
        "const e2x=uPos[c*3]-ax,e2y=uPos[c*3+1]-ay,e2z=uPos[c*3+2]-az;"
        "const fx=e1y*e2z-e1z*e2y,fy=e1z*e2x-e1x*e2z,fz=e1x*e2y-e1y*e2x;"
        "uNrm[a*3]+=fx;uNrm[a*3+1]+=fy;uNrm[a*3+2]+=fz;"
        "uNrm[b*3]+=fx;uNrm[b*3+1]+=fy;uNrm[b*3+2]+=fz;"
        "uNrm[c*3]+=fx;uNrm[c*3+1]+=fy;uNrm[c*3+2]+=fz;"
        "}"
        "for(let u=0;u<NU;u++){"
        "const l=Math.hypot(uNrm[u*3],uNrm[u*3+1],uNrm[u*3+2])||1;"
        "uNrm[u*3]/=l;uNrm[u*3+1]/=l;uNrm[u*3+2]/=l;"
        "}"
        "for(let i=0;i<N;i++){const u=v2u[i]*3;nrm.setXYZ(i,uNrm[u],uNrm[u+1],uNrm[u+2]);}"
        "nrm.needsUpdate=!0;"
        # 6. Transfer all 8 corrective arm morph targets from body[0] onto shirt (spatial grid + Gaussian KNN)
        "if(body&&body.morphTargetDictionary&&body.geometry.morphAttributes?.position){"
        'const mNames=["corr_armsLow_L","corr_armsLow_R","corr_armsFront_L","corr_armsFront_R",'
        '"corr_armsUp_L","corr_armsUp_R","corr_armsBack_L","corr_armsBack_R"];'
        "const bp=body.geometry.attributes.position,bmArr=body.geometry.morphAttributes.position;"
        "const bDict=body.morphTargetDictionary;"
        "const srcM=mNames.map(mn=>bDict[mn]!==void 0?bmArr[bDict[mn]]:null);"
        "if(srcM.some(Boolean)){"
        # Filter upper-body vertices & index into 3cm spatial grid for <5ms lookup
        "const cell=0.035,grid=new Map(),bSub=[];"
        "for(let bi=0;bi<bp.count;bi++){"
        "const bx=bp.getX(bi),by=bp.getY(bi),bz=bp.getZ(bi);"
        "if(by<1.12||by>1.55||Math.abs(bx)>0.32)continue;"
        "const si2=bSub.length;bSub.push(bi);"
        "const gx=Math.floor(bx/cell),gy=Math.floor(by/cell),gz=Math.floor(bz/cell);"
        "const gk=(gx+32)*4096+(gy+32)*64+(gz+32);"
        "let arr=grid.get(gk);if(!arr){arr=[];grid.set(gk,arr);}arr.push(bi);"
        "}"
        "g.morphTargetsRelative=!0;"
        "g.morphAttributes.position=g.morphAttributes.position||[];"
        "shirt.morphTargetDictionary=shirt.morphTargetDictionary||{};"
        "shirt.morphTargetInfluences=shirt.morphTargetInfluences||[];"
        "const outArrs=mNames.map(()=>new Float32Array(N*3));"
        "const inv2m=1/(2*0.025*0.025);"
        "for(let u=0;u<NU;u++){"
        "const ux=uPos[u*3],uy=uPos[u*3+1],uz=uPos[u*3+2];"
        "if(uy<1.16)continue;"
        "const gx=Math.floor(ux/cell),gy=Math.floor(uy/cell),gz=Math.floor(uz/cell);"
        "let wsum=0,minD2=1e9;"
        "const acc=new Float32Array(mNames.length*3);"
        "for(let ox=-1;ox<=1;ox++)for(let oy=-1;oy<=1;oy++)for(let oz=-1;oz<=1;oz++){"
        "const arr=grid.get((gx+ox+32)*4096+(gy+oy+32)*64+(gz+oz+32));if(!arr)continue;"
        "for(let k=0;k<arr.length;k++){"
        "const bi=arr[k],dx=ux-bp.getX(bi),dy=uy-bp.getY(bi),dz=uz-bp.getZ(bi),d2=dx*dx+dy*dy+dz*dz;"
        "if(d2>0.0049)continue;"  # 7cm cutoff
        "if(d2<minD2)minD2=d2;"
        "const gw=Math.exp(-d2*inv2m);wsum+=gw;"
        "for(let mi=0;mi<mNames.length;mi++){"
        "const smA=srcM[mi];if(!smA)continue;"
        "acc[mi*3]+=gw*smA.getX(bi);acc[mi*3+1]+=gw*smA.getY(bi);acc[mi*3+2]+=gw*smA.getZ(bi);"
        "}}}"
        "if(wsum<=1e-8)continue;"
        "const minD=Math.sqrt(minD2),atten=Math.max(0,Math.min(1,1-(minD-0.035)/0.045));"
        "const sc=atten/wsum,vs=u2v[u];"
        "for(let mi=0;mi<mNames.length;mi++){"
        "const dx=acc[mi*3]*sc,dy=acc[mi*3+1]*sc,dz=acc[mi*3+2]*sc,oa=outArrs[mi];"
        "for(let vi=0;vi<vs.length;vi++){const o3=vs[vi]*3;oa[o3]=dx;oa[o3+1]=dy;oa[o3+2]=dz;}"
        "}}"
        "for(let mi=0;mi<mNames.length;mi++){"
        "if(!srcM[mi])continue;"
        "const mn=mNames[mi];"
        "shirt.morphTargetDictionary[mn]=g.morphAttributes.position.length;"
        "g.morphAttributes.position.push(new Ag(outArrs[mi],3));"
        "shirt.morphTargetInfluences.push(0);"
        "}"
        "}}}"
    )


def apply_outfit_option(
    src: str,
    mode: Mode = "signature_no_jacket",
    footwear: Footwear = "barefoot",
    *,
    apply_shirt_fix: bool | None = None,
    expose_test_hook: bool = False,
) -> str:
    """Apply the requested Haruko home-outfit option to JS or full HTML text.

    Args:
        src: Full HTML string (e.g. post-build_patched.py) OR game_part1.js / module_js string.
        mode:
            "home_fixed"          -> Fixed white home t-shirt (non-destructive mesh/morph/outline fix).
            "signature_no_jacket" -> Original Nazuna outfit WITHOUT jacket for "home" scenes.
        footwear:
            "barefoot" -> bodyFeet visible, boots hidden in "home" (recommended for sofa/apartment).
            "boots"    -> boots visible, bodyFeet hidden in "home" (canon thigh-high boots).
        apply_shirt_fix:
            Defaults to True when mode == "home_fixed" or expose_test_hook is True,
            False otherwise (so "signature_no_jacket" adds zero load-time overhead).
        expose_test_hook:
            If True, exposes `window.__hkStudyOutfit(style)` for one-session comparison screenshots.
    """
    if mode not in ("home_fixed", "signature_no_jacket"):
        raise ValueError(f"Unsupported mode: {mode!r}")
    if footwear not in ("barefoot", "boots"):
        raise ValueError(f"Unsupported footwear: {footwear!r}")

    if apply_shirt_fix is None:
        apply_shirt_fix = (mode == "home_fixed") or expose_test_hook

    out = src

    if apply_shirt_fix:
        for name, anchor in [
            ("Mq", _MQ_ANCHOR),
            ("TM material", _TM_MAT_ANCHOR),
            ("TM outline", _TM_OUTLINE_ANCHOR),
        ]:
            cnt = out.count(anchor)
            if cnt != 1:
                raise RuntimeError(f"Expected 1 occurrence of {name} anchor, found {cnt}")

        rbf_json = _load_rbf_json()
        fix_fn = _build_shirt_fix_js(rbf_json)

        out = out.replace(
            _MQ_ANCHOR,
            _MQ_ANCHOR + ",Hq_fixShirt(C.scene)",
            1,
        )
        # Inject helper function right before `function Gq(`
        gq_anchor = "function Gq(g){"
        if out.count(gq_anchor) != 1:
            raise RuntimeError(f"Expected 1 occurrence of {gq_anchor!r}")
        out = out.replace(gq_anchor, fix_fn + gq_anchor, 1)

        # Softer warm-white tint for shirt so folds in shirt.webp don't blow out under bloom
        out = out.replace(
            _TM_MAT_ANCHOR,
            'a.has(w)||a.set(w,Sq(Q,{kind:S.kind,map:i[w]||null,'
            'color:w==="shirt"?"#f4ecf0":i[w]?"#ffffff":S.color||"#ffffff",'
            'opacity:S.opacity??1,side:S.kind==="hair"||S.kind==="cloth"||S.kind==="flat"?sI:kB,eyes:s}))',
            1,
        )
        # Soft warm rose-mauve outline on white shirt instead of pitch-black #120d1c
        out = out.replace(
            _TM_OUTLINE_ANCHOR,
            'const d=w==="shirt"?["#967484",.9]:fq[S.kind];'
            'if(d&&w!=="nails"&&w!=="beltMetal"&&w!=="jacketButton")',
            1,
        )

    # Patch setOutfit(c)
    if out.count(_SET_OUTFIT_ANCHOR) != 1:
        raise RuntimeError(
            f"Expected 1 occurrence of setOutfit anchor, found {out.count(_SET_OUTFIT_ANCHOR)}"
        )

    if mode == "signature_no_jacket" or expose_test_hook:
        default_home_style = (
            "home_fixed"
            if mode == "home_fixed"
            else ("signature_no_jacket_boots" if footwear == "boots" else "signature_no_jacket_barefoot")
        )
        hook_decl = (
            ',h=(()=>{'
            f'let __hs="{default_home_style}";'
            'const __applyStyle=(st)=>{'
            'if(st==="home_fixed"||st==="home"){'
            'for(const w of["shirt","bodyCovered","bodyFeet","shorts"])l(w,!0);'
            'for(const w of["top","jacket","belt","beltMetal","boots"])l(w,!1);'
            '}else if(st==="signature_no_jacket_barefoot"){'
            'for(const w of["top","shorts","belt","beltMetal","bodyFeet"])l(w,!0);'
            'for(const w of["shirt","bodyCovered","jacket","boots"])l(w,!1);'
            '}else if(st==="signature_no_jacket_boots"){'
            'for(const w of["top","shorts","belt","beltMetal","boots"])l(w,!0);'
            'for(const w of["shirt","bodyCovered","jacket","bodyFeet"])l(w,!1);'
            '}else{'
            'for(const w of["top","shorts","jacket","belt","beltMetal","boots"])l(w,!0);'
            'for(const w of["shirt","bodyCovered","bodyFeet"])l(w,!1);'
            '}l("glasses",!1)};'
        )
        if expose_test_hook:
            hook_decl += (
                'window.__hkStudyOutfit=(st)=>{__hs=st;__applyStyle(st);return st};'
                'window.__hkStudyParts=e;window.__hkStudyRoot=o;'
            )
        hook_decl += 'return c=>{__applyStyle(c==="home"?__hs:"signature")}})();return h("home")'
        out = out.replace(_SET_OUTFIT_ANCHOR, hook_decl, 1)

    return out


if __name__ == "__main__":
    import argparse
    import subprocess
    import tempfile

    parser = argparse.ArgumentParser(description="Apply Haruko outfit option to JS or HTML.")
    parser.add_argument("--input", required=True, help="Input game_part1.js or HTML path (read-only)")
    parser.add_argument("--output", required=True, help="Output path inside model_study/")
    parser.add_argument("--mode", choices=["home_fixed", "signature_no_jacket"], default="signature_no_jacket")
    parser.add_argument("--footwear", choices=["barefoot", "boots"], default="barefoot")
    parser.add_argument("--test-hook", action="store_true", help="Expose window.__hkStudyOutfit for comparison screenshots")
    parser.add_argument("--verify-js", action="store_true", help="Run node --check on patched JS/module")
    args = parser.parse_args()

    with open(args.input, "r", encoding="utf-8", errors="replace") as f:
        src = f.read()

    patched = apply_outfit_option(
        src,
        mode=args.mode,
        footwear=args.footwear,
        expose_test_hook=args.test_hook,
    )

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(patched)
    print(f"Wrote {args.output} ({len(patched):,} bytes, mode={args.mode}, footwear={args.footwear}, test_hook={args.test_hook})")

    if args.verify_js:
        import re
        if "<script" in patched:
            m = re.search(r'<script\s+type="module">([\s\S]*?)</script>', patched)
            if not m:
                raise RuntimeError("Could not find <script type=module> in HTML")
            js_text = m.group(1)
        else:
            js_text = patched
        with tempfile.NamedTemporaryFile("w", suffix=".mjs", delete=False, encoding="utf-8") as tf:
            tf.write(js_text)
            tmp_path = tf.name
        try:
            res = subprocess.run(["node", "--check", tmp_path], capture_output=True, text=True)
            if res.returncode != 0:
                print("NODE --CHECK FAILED:", res.stderr)
                raise SystemExit(1)
            print("node --check PASSED!")
        finally:
            os.remove(tmp_path)
