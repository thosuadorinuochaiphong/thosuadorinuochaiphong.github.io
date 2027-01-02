#!/usr/bin/env python3
from pathlib import Path
from html import escape
import re, json

SITES = {
 "minh-hiep": {"base":"https://thosuadorinuochaiphong.github.io","prefix":"","name":"Minh Hiệp – Dò tìm và sửa rò rỉ nước","phone":"0941689899","display":"0941 689 899","color":"#073b70"},
 "dien-nuoc-24h": {"base":"https://thosuadorinuochaiphong.github.io/dien-nuoc-24h","prefix":"dien-nuoc-24h/","name":"Thợ sửa điện nước tại nhà Hải Phòng 24H","phone":"0836689899","display":"0836 689 899","color":"#082b50"}
}

def parse(path):
 raw=path.read_text(encoding="utf-8")
 if not raw.startswith("---\n"): raise ValueError(f"{path}: thiếu front matter")
 _, front, body=raw.split("---",2); meta={}
 for line in front.strip().splitlines():
  if ":" in line:
   k,v=line.split(":",1); meta[k.strip()]=v.strip().strip('"').strip("'")
 for k in ("title","description","slug","date"):
  if not meta.get(k): raise ValueError(f"{path}: thiếu {k}")
 if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",meta["slug"]): raise ValueError(f"{path}: slug không hợp lệ")
 if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",meta["date"]): raise ValueError(f"{path}: ngày không hợp lệ")
 return meta,body.strip()

def md_html(md):
 out=[]; para=[]; listing=False
 def flush():
  if para:
   s=escape(" ".join(para))
   s=re.sub(r"\*\*(.+?)\*\*",r"<strong>\1</strong>",s)
   s=re.sub(r"\*(.+?)\*",r"<em>\1</em>",s)
   out.append("<p>"+s+"</p>"); para.clear()
 def close():
  nonlocal listing
  if listing: out.append("</ul>"); listing=False
 for line in md.splitlines():
  s=line.strip()
  if not s: flush(); close()
  elif s.startswith("#"):
   flush(); close(); n=min(len(s)-len(s.lstrip("#")),3); out.append(f"<h{n}>{escape(s[n:].strip())}</h{n}>")
  elif s.startswith("- ") or s.startswith("* "):
   flush()
   if not listing: out.append("<ul>"); listing=True
   out.append("<li>"+escape(s[2:])+"</li>")
  else: close(); para.append(s)
 flush(); close()
 return "\n".join(out)

def main():
 published=[]
 for key,cfg in SITES.items():
  q=Path("publish-queue")/key; q.mkdir(parents=True,exist_ok=True)
  files=sorted(q.glob("*.md"))
  if not files: print("No queued article:",key); continue
  src=files[0]; meta,body=parse(src)
  folder=Path(cfg["prefix"])/"bai-viet"/meta["slug"]; target=folder/"index.html"
  if target.exists(): raise RuntimeError("Không ghi đè bài đã tồn tại: "+str(target))
  folder.mkdir(parents=True,exist_ok=True)
  url=cfg["base"]+"/bai-viet/"+meta["slug"]+"/"
  title=escape(meta["title"]); desc=escape(meta["description"],quote=True)
  schema={"@context":"https://schema.org","@type":"Article","headline":meta["title"],"description":meta["description"],"datePublished":meta["date"],"dateModified":meta["date"],"mainEntityOfPage":url,"author":{"@type":"Organization","name":cfg["name"]},"publisher":{"@type":"Organization","name":cfg["name"]}}
  html=f'''<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} | {escape(cfg["name"])}</title><meta name="description" content="{desc}"><meta name="robots" content="index,follow"><link rel="canonical" href="{url}"><meta property="og:type" content="article"><meta property="og:locale" content="vi_VN"><meta property="og:title" content="{title}"><meta property="og:description" content="{desc}"><meta property="og:url" content="{url}"><script type="application/ld+json">{json.dumps(schema,ensure_ascii=False)}</script><style>*{{box-sizing:border-box}}body{{margin:0;font:16px/1.8 Arial,sans-serif;color:#203247;background:#f5f8fb}}header{{background:{cfg["color"]};color:white;padding:18px 4%}}header a{{color:white;text-decoration:none;font-weight:bold}}main{{max-width:850px;margin:28px auto;padding:30px;background:white;border-radius:14px}}h1,h2,h3{{color:{cfg["color"]};line-height:1.3}}.meta,footer{{color:#68798a;font-size:14px}}.cta{{margin-top:28px;padding:20px;background:#eff7ff;border-radius:12px}}.cta a{{display:inline-block;padding:10px 15px;background:#087bc1;color:white;text-decoration:none;border-radius:8px}}</style></head><body><header><a href="{cfg["base"]}/">{escape(cfg["name"])}</a></header><main><p class="meta">Ngày đăng: {meta["date"]}</p><h1>{title}</h1>{md_html(body)}<section class="cta"><strong>Cần hỗ trợ tại Hải Phòng?</strong><p>Liên hệ mô tả tình trạng để xác nhận phạm vi công việc và lịch phù hợp.</p><a href="tel:{cfg["phone"]}">Gọi {cfg["display"]}</a></section><p><a href="{cfg["base"]}/bai-viet/">Xem các bài viết khác</a></p></main><footer style="text-align:center;padding:24px">{escape(cfg["name"])}</footer></body></html>'''
  target.write_text(html,encoding="utf-8"); src.unlink()
  published.append((key,cfg,meta,url))
  print("Published:",url)
 if not published: print("Nothing to publish"); return
 sitemap=Path("sitemap.xml")
 xml=sitemap.read_text(encoding="utf-8") if sitemap.exists() else '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n</urlset>\n'
 for key,cfg,meta,url in published:
  if url not in xml: xml=re.sub(r"</urlset>\s*$",f"  <url><loc>{escape(url)}</loc><lastmod>{meta['date']}</lastmod></url>\n</urlset>\n",xml)
 for key,cfg in SITES.items():
  folder=Path(cfg["prefix"])/"bai-viet"
  if not folder.exists(): continue
  cards=[]
  for page in sorted(folder.glob("*/index.html"),reverse=True):
   content=page.read_text(encoding="utf-8")
   title=re.search(r"<h1>(.*?)</h1>",content,re.S)
   desc=re.search(r'<meta name="description" content="(.*?)">',content)
   if title: cards.append(f'<article><h2><a href="/{cfg["prefix"]}bai-viet/{page.parent.name}/">{title.group(1)}</a></h2><p>{desc.group(1) if desc else ""}</p></article>')
  index=folder/"index.html"
  if not index.exists():
   index.write_text(f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Bài viết | {escape(cfg["name"])}</title><meta name="robots" content="index,follow"><link rel="canonical" href="{cfg["base"]}/bai-viet/"></head><body style="font:16px/1.7 Arial,sans-serif;max-width:850px;margin:30px auto;padding:20px"><h1>Bài viết chuyên môn</h1>{"".join(cards)}<p><a href="{cfg["base"]}/">Về trang chủ</a></p></body></html>',encoding="utf-8")
  index_url=cfg["base"]+"/bai-viet/"
  if index_url not in xml: xml=re.sub(r"</urlset>\s*$",f"  <url><loc>{escape(index_url)}</loc></url>\n</urlset>\n",xml)
 sitemap.write_text(xml,encoding="utf-8")

if __name__=="__main__": main()
