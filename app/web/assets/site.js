"use strict";
const main = document.querySelector("main");
const nav = document.querySelector("nav");
const note = document.querySelector("#notice");
const esc = s => String(s ?? "").replace(/[&<>"']/g,c=>`&#${c.charCodeAt(0)};`);
const date = s => esc(new Date(s).toLocaleString("zh-CN",{hour12:false}));
const id = s => /^[1-9]\d{0,18}$/.test(s) && BigInt(s)<=9223372036854775807n;
const list = (rows,render,empty="暂无记录") => rows.length ? rows.map(render).join("") : `<p class="meta">${empty}</p>`;
const person = (uid,name="用户") => `<a href="#user/${uid}">${esc(name)} · ${uid}</a>`;
const movie = (wid,title=`电影 #${wid}`) => `<a href="#work/${wid}">${esc(title)}</a>`;
let me, generation=0, writing=false;

function notify(message="",error=false){
  note.setAttribute("role",error?"alert":"status");
  note.hidden=!message;
  note.textContent=message;
}

// Convert numeric IDs to decimal text before using them in URLs or controls.
// Never accept a rounded key on browsers without JSON source access.
function decode(text){
  return JSON.parse(text,(key,value,ctx)=>{
    if(typeof value!=="number") return value;
    if(Number.isInteger(value) && !Number.isSafeInteger(value)){
      if(!ctx?.source) throw Error("请使用支持无损整数读取的新版浏览器");
      return ctx.source;
    }
    return /_(id|seq)$/.test(key)? String(value) : value;
  });
}
function encode(data){
  if(data?.work_id!==undefined){
    if(!id(data.work_id)) throw Error("作品编号不合法");
    return `{"work_id":${data.work_id},"recommendation":${JSON.stringify(data.recommendation)}}`;
  }
  return JSON.stringify(data);
}
async function api(path,method="GET",data){
  const options={method,credentials:"same-origin",cache:"no-store",mode:"same-origin"};
  if(data){
    options.headers={"Content-Type":"application/json"};
    options.body=encode(data);
  }
  const res=await fetch("/api"+path,options);
  if(res.status===204) return;
  const result=decode(await res.text());
  if(!res.ok){
    const err=Error(result.error?.message || `请求失败 (${res.status})`);
    err.code=result.error?.code;
    throw err;
  }
  return result;
}
async function identity(){
  try{return await api("/me");}
  catch(err){if(err.code!=="AUTH_REQUIRED") throw err;}
}
function menu(route){
  const link=(key,title,cls="")=>`<a class="${cls}" href="#${key}" ${key===route?'aria-current="page"':""}>${title}</a>`;
  nav.innerHTML=`<a class="brand" href="#films">新豆瓣</a>${link("films","电影")}${link("top","高分榜")}${link("lists","片单")}
    ${me?`${link("people","关注与粉丝")}${link("feed","动态")}${link("mine",esc(me.nickname)+" · 个人记录","push")}
      <button data-action="logout">退出</button>`:link("login","登录","push")+link("signup","注册","btn")}`;
}
function auth(signup){
  return `<section class="auth"><h1>${signup?"注册账号":"登录"}</h1>
    <form class="stack" data-action="${signup?"signup":"login"}" method="post">
      <label>用户名<input name="username" autocomplete="username" required></label>
      ${signup?'<label>昵称<input name="nickname" required></label>':""}
      <label>密码<input type="password" name="password" autocomplete="${signup?"new":"current"}-password" required></label>
      <button class="primary">${signup?"创建账号":"登录"}</button>
      ${signup?'<a href="#login">已有账号，去登录</a>':'<a href="#signup">注册新账号</a>'}
    </form></section>`;
}
function pager(route,params,page){
  const offset=BigInt(page.offset), limit=BigInt(page.limit);
  function link(n,title){
    const q=new URLSearchParams(params);
    q.set("offset",n<0n?0:n);
    return `<a class="btn" href="#${route}?${esc(q)}">${title}</a>`;
  }
  return `<div class="row pager">${offset?link(offset-limit,"上一页"):""}
    ${offset+limit<BigInt(page.total)?link(offset+limit,"下一页"):""}</div>`;
}
async function films(q){
  const [{items:tags},page]=await Promise.all([api("/tags"),api(`/works?${q}`)]);
  return `<h1>电影库</h1>
    <section><form data-action="search">
      <div class="row"><input aria-label="电影名称" name="q" placeholder="输入片名关键词" value="${esc(q.get("q"))}">
      <button class="primary">搜索</button><a href="#films">重置</a></div>
      <div class="tags"><small>类型 · 同时满足所选全部类型</small>${tags.map(t=>`<label><input type="checkbox" name="tag_id" value="${t.tag_id}"
        ${q.getAll("tag_id").includes(t.tag_id)?"checked":""}>${esc(t.name)}</label>`).join("")}</div>
    </form></section>
    <h2>共 ${page.total} 部电影</h2><div class="grid">
    ${list(page.items,w=>`<a class="card" href="#work/${w.work_id}"><span class="ticket">${esc(w.year)}</span>
      <span>${esc(w.title)}<small>查看详情 →</small></span></a>`,"没有匹配的电影，试试其他片名或类型。")}</div>${pager("films",q,page)}`;
}
async function rankings(q){
  const page=await api(`/rankings?${q}`);
  return `<h1>高分榜</h1><p class="meta">按站内均分排名 · 同分时评分人数多者优先 · 演示账号的评分也计入统计</p><section>
    ${list(page.items,r=>`<article class="row"><b>第 ${r.rank_no} 名</b>${movie(r.work.work_id,r.work.title)}
    <small>${esc(r.work.year)}</small><strong class="score push">${r.stats.display_stars}</strong>
    <small>${r.stats.rating_count} 人评分</small></article>`,"暂无上榜电影")}</section>${pager("top",q,page)}`;
}
function stats(s){
  return `<aside id="stats"><h2>站内评分</h2><p class="meta">演示账号的评分也计入统计</p><p><strong class="score">${s.display_stars??"暂无评分"}</strong>
    <small>${s.rating_count} 人评分</small></p>
    ${[5,4,3,2,1].map(n=>`<div class="bin">${n} 星<meter aria-label="${n} 星人数" min="0"
      max="${s.rating_count||1}" value="${s["star_"+n]}"></meter><span>${s["star_"+n]} 人</span></div>`).join("")}</aside>`;
}
function source(s){
  const r=s.reference_rating;
  return `<section class="source"><h2>豆瓣参考分 ${esc(r.value)} <small>原量表 ${esc(r.worst)}–${esc(r.best)} · 版本 ${s.version_no}</small></h2>
    <div class="meta">收录时间依据 ${esc(s.time_source)} · ${date(s.retrieved_at)} · ${esc(s.method)}<br>${esc(s.url)}</div>
    <details><summary>豆瓣示例短评（${s.comments.length}）· 只读</summary>
    ${s.comments.map(c=>`<article><small>作者未提供 · 来源 ${esc(c.source_id)}</small><p>${esc(c.body)}</p></article>`).join("")}</details></section>`;
}
function interaction(wid,records){
  const find=r=>r.work_id===wid;
  const status=records.statuses.find(find)?.status;
  const rating=records.ratings.find(find);
  return `<section><h2>我的观影</h2><div class="stack">
    <div class="row">${["想看","在看","看过"].map(s=>`<button data-action="mark" data-key="${wid}" aria-pressed="${s===status}">${s}</button>`).join("")}</div>
    <form class="row" data-action="rate" data-key="${wid}" data-seq="${rating?.publication_seq??""}">
    ${rating?`<span>已评 ${rating.stars} 星</span>`:""}
    <select name="stars" aria-label="我的评分" required><option value="">选择星级</option>
    ${[1,2,3,4,5].map(n=>`<option value="${n}" ${rating?.stars===n?"selected":""}>${n} 星</option>`).join("")}</select>
    <button class="primary">${rating?"改分":"提交评分"}</button>
    ${rating?`<button type="button" class="danger" data-action="unrate" data-key="${wid}" data-seq="${rating.publication_seq}">删除评分</button>`:""}</form>
    <details><summary>加入片单</summary>${records.playlists.length?`<form class="stack" data-action="add" data-key="${wid}">
      <select name="playlist" aria-label="选择片单">${records.playlists.map(p=>`<option value="${p.playlist_id}">${esc(p.name)} · ${p.playlist_id}</option>`).join("")}</select>
      <textarea name="recommendation" aria-label="推荐语" placeholder="推荐语（选填）"></textarea><button>确认加入</button></form>`:""}
      <a href="#lists">新建或查看片单</a></details></div></section>`;
}
function review(r,account){
  const key=r.review_id;
  const own=account?.user_id===r.user_id;
  return `<article id="review-${key}"><div class="row">${person(r.user_id,r.nickname)}${r.is_demo?"<small>演示账号</small>":""}<small>${date(r.created_at)}</small>
    <small class="push">${r.like_count} 人觉得有用</small></div><p>${esc(r.body)}</p>
    ${!account?"":own?`<details><summary>编辑短评</summary><form data-action="edit" data-key="${key}">
    <textarea name="body" aria-label="修改正文" required>${esc(r.body)}</textarea><div class="row"><button>保存修改</button>
    <button class="danger" type="button" data-action="erase" data-key="${key}">删除短评</button></div></form></details>`:
    `<div class="row"><button data-action="like" data-key="${key}">有用</button><button data-action="unlike" data-key="${key}">取消有用</button></div>`}</article>`;
}
async function detail(key,account){
  const w=await api(`/works/${key}`);
  const records=account && await api("/me/records");
  return `<p><a href="#films">← 电影库</a></p><div class="split"><section><h1>${esc(w.title)} <small>${esc(w.year)}</small></h1>
    <p>导演署名　${w.directors.map(d=>esc(d.name)).join(" / ")}</p>
    <p class="meta">发行　${w.releases.map(d=>esc(d.release_date)+" "+esc(d.label)).join(" / ")}</p>
    <p class="row">${w.tags.map(t=>`<a class="chip" href="#films?tag_id=${t.tag_id}">${esc(t.name)}</a>`).join("")}</p>
    <p class="body">${esc(w.summary)}</p></section>${stats(w.stats)}</div>
    ${records?interaction(key,records):""}
    <section id="reviews"><h2>站内短评（${w.reviews.length}）</h2>
    ${records?`<form data-action="post" data-key="${key}"><textarea required name="body" aria-label="短评正文" placeholder="写下你的感受"></textarea><p><button class="primary">发表短评</button></p></form>`:""}
    ${list(w.reviews,r=>review(r,account),"暂无站内短评")}</section>
    <p class="meta">豆瓣条目 ${esc(w.subject_id)} · 以下资料独立展示，不计入站内评分</p>${w.sources.map(source).join("")}`;
}
function collection(p){
  return `<article><a href="#list/${p.playlist_id}">${esc(p.name)}</a> <small>${date(p.created_at)}</small><p>${esc(p.description)}</p></article>`;
}
function userLookup(label){
  return `<form data-action="lookup" class="row">
    <input name="uid" aria-label="用户编号" placeholder="输入用户编号" inputmode="numeric" required>
    <button class="primary">${label}</button></form>`;
}
async function lists(account){
  return `<h1>片单</h1><section>${userLookup("查看公开片单")}</section>${account?`
    <section><h2>新建片单</h2><form class="stack" data-action="create">
    <input name="name" aria-label="片单名称" placeholder="片单名称" required>
    <textarea name="description" aria-label="片单简介" placeholder="片单简介（选填）"></textarea><button class="primary">创建片单</button></form></section>
    <section><h2>我的片单</h2>${list((await api(`/users/${account.user_id}/playlists`)).items,collection)}</section>`:""}`;
}
async function profile(uid,account){
  const back=account?'<a href="#people">← 关注与粉丝</a>':'<a href="#lists">← 片单</a>';
  let playlists;
  try{
    playlists=await api(`/users/${uid}/playlists`);
  }catch(err){
    if(err.code!=="NOT_FOUND") throw err;
    return `<p>${back}</p><h1>用户不存在</h1><section><p>未找到编号为 ${uid} 的用户，请核对后重新查询。</p>${userLookup("查找用户")}</section>`;
  }
  const other=account && uid!==account.user_id;
  const active=other && (await api("/me/following")).items.some(p=>p.user_id===uid);
  return `<p>${back}</p><h1>用户主页</h1>
    <p class="row">用户编号 ${uid}${other?`<button class="${active?"":"primary"}" data-action="${active?"unfollow":"follow"}" data-key="${uid}">${active?"取消关注":"关注"}</button>`:account?"（我）":""}</p>
    <section><h2>公开片单</h2>${list(playlists.items,collection,"暂无公开片单")}</section>`;
}
function editNote(pid,field,value,wid=""){
  const label=wid?"推荐语":"片单简介";
  return `<details><summary>编辑${label}</summary><form class="stack" data-action="${field}" data-key="${pid}" data-work="${wid}">
    <textarea aria-label="${label}" name="${field}" placeholder="留空保存即可清空">${esc(value)}</textarea>
    <button>保存${label}</button></form></details>`;
}
async function playlist(pid,account){
  const {playlist:p,items}=await api(`/playlists/${pid}`);
  const own=account?.user_id===p.owner_id;
  return `<h1>${esc(p.name)}</h1><p>${person(p.owner_id)} · ${date(p.created_at)}</p><p class="body">${esc(p.description)}</p>
    ${own?editNote(pid,"description",p.description):""}
    <section><h2>收录 ${items.length} 部电影</h2>
    ${list(items,i=>`<article>${movie(i.work_id,i.work.title)} <small>${esc(i.work.year)}</small><p>${esc(i.recommendation)}</p>
      ${own?`${editNote(pid,"recommendation",i.recommendation,i.work_id)}<button data-action="remove" data-key="${pid}" data-work="${i.work_id}">移除作品</button>`:""}</article>`,"还没有收录电影")}</section>
    ${own?`<div class="row"><a href="#films">从电影详情页加入作品 →</a>
    <button class="danger push" data-action="drop" data-key="${pid}">删除片单</button></div>`:""}`;
}
async function titles(rows){
  const needed=new Set(rows.map(r=>r.work_id)), names=new Map();
  for(let offset=0;needed.size;offset+=100){
    const page=await api(`/works?offset=${offset}&limit=100`);
    for(const w of page.items){
      names.set(w.work_id,w.title);
      needed.delete(w.work_id);
    }
    if(!page.items.length || offset+100>=page.total) break;
  }
  return r=>movie(r.work_id,names.get(r.work_id));
}
async function mine(account){
  const r=await api("/me/records");
  const link=await titles([...r.statuses,...r.ratings,...r.reviews]);
  return `<h1>个人记录</h1><p>${esc(account.nickname)} · ${esc(account.username)} · 用户 ${account.user_id} · 注册于 ${date(account.registered_at)}</p>
    <div class="split"><div>${[["ratings","评分"],["reviews","短评"],["statuses","标记"]].map(([key,title])=>
    `<section id="${key}"><h2>${title}（${r[key].length}）</h2>
      ${list(r[key],v=>`<article>${link(v)} <small>${date(v.updated_at)}</small><p>${esc(v.body??v.status??v.stars+" 星")}</p></article>`)}</section>`).join("")}</div>
    <aside><h2>我的片单</h2>${list(r.playlists,collection)}<a href="#lists">管理片单</a></aside></div>`;
}
async function people(){
  const [following,followers]=await Promise.all([api("/me/following"),api("/me/followers")]);
  return `<h1>关注与粉丝</h1>
    <section><h2>查找用户</h2><p class="meta">输入用户编号，或点击短评作者的昵称，进入用户主页。</p>
    ${userLookup("查找用户")}</section>
    <div class="grid people">${[following,followers].map(({items},i)=>`<section id="${i?"followers":"following"}">
    <h2>${i?"我的粉丝":"我的关注"}（${items.length}）</h2>${list(items,p=>`<article class="row">${person(p.user_id,p.nickname)}
    ${i?"":`<button class="push" data-action="unfollow" data-key="${p.user_id}">取消关注</button>`}</article>`)}</section>`).join("")}</div>`;
}
async function feed(q){
  const {items,next_before}=await api(`/me/feed?${q}`);
  const link=await titles(items);
  return `<h1>关注动态</h1><p class="meta">每页从早到晚 · 显示当前关注用户的最新评分和短评 · 取关后隐藏，重新关注后可见</p>
    <section id="events">${list(items,r=>`<article data-seq="${r.publication_seq}">${person(r.user_id)} ${r.kind==="rating"?"评分":"短评"} · ${link(r)}
    <p>${esc(r.body??r.stars+" 星")}</p><small>${date(r.created_at)}</small></article>`,"暂无动态")}</section>
    <div class="row">${next_before?`<a href="#feed?${esc(new URLSearchParams(next_before))}">更早动态</a>`:""}<a href="#feed">最新动态</a></div>`;
}
async function screen(route,key,q,account){
  if(["user","list","work"].includes(route) && !id(key)) throw Error("编号不合法");
  switch(route){
    case "films": return films(q);
    case "top": return rankings(q);
    case "work": return detail(key,account);
    case "user": return profile(key,account);
    case "list": return playlist(key,account);
    case "lists": return lists(account);
    case "signup": case "login": return account?mine(account):auth(route==="signup");
    case "mine": case "feed": case "people":
      if(!account) return auth(false);
      return route==="mine"?mine(account):route==="people"?people():feed(q);
    default: throw Error("页面不存在");
  }
}
async function render(message="",reset=false){
  const ticket=++generation;
  const [path,query]=(location.hash.slice(1)||"films").split("?");
  const [route,key]=path.split("/");
  main.setAttribute("aria-busy","true");
  notify();
  try{
    const account=await identity();
    const html=await screen(route,key,new URLSearchParams(query),account);
    if(ticket!==generation) return;
    me=account;
    menu(route);
    main.innerHTML=html;
    notify(message);
    document.title=(main.querySelector("h1")?.textContent.trim()||"电影")+" · 新豆瓣";
  }catch(err){
    if(ticket!==generation) return;
    if(err.code==="AUTH_REQUIRED") me=undefined;
    menu(route);
    main.innerHTML='<a href="#films">返回电影库</a>';
    notify(err.message,true);
  }finally{
    if(ticket===generation){
      main.setAttribute("aria-busy","false");
      if(reset) scrollTo(0,0);
    }
  }
}
function go(hash,message=""){
  if(location.hash!=="#"+hash) history.pushState(null,"","#"+hash);
  return render(message,true);
}
async function act(el){
  if(writing || main.getAttribute("aria-busy")==="true") return;
  const {action,key,seq,work}=el.dataset;
  const form=el.tagName==="FORM"?new FormData(el):null;
  const data=form && Object.fromEntries(form);
  if(action==="search") return go("films?"+new URLSearchParams(form));
  if(action==="lookup"){
    if(!id(data.uid)) return notify("请输入有效的用户编号",true);
    return go("user/"+data.uid);
  }
  if(["drop","erase","unrate","remove","unfollow"].includes(action) &&
     !confirm(`确认${el.textContent}？`)) return;
  const rating=`/works/${key}/ratings`;
  const review=`/reviews/${key}`;
  const items=`/playlists/${key}/items`;
  const follow=`/me/following/${key}`;
  const ticket=generation;
  writing=true;
  notify();
  try{
    if((await identity())?.user_id!==me?.user_id){
      await render();
      return notify("登录状态已变化，请核对账号后重新操作",true);
    }
    if(ticket!==generation) return;
    let target, message="已保存";
    switch(action){
      case "signup": await api("/users","POST",data); target="login"; message="注册成功，请登录"; break;
      case "login": await api("/sessions","POST",data); target="films"; message="登录成功"; break;
      case "logout": await api("/sessions/current","DELETE"); target="films"; message="已退出"; break;
      case "mark": await api(`/works/${key}/status`,"PUT",{status:el.textContent}); break;
      case "rate": await api(seq?`${rating}/${seq}`:rating,seq?"PATCH":"POST",{stars:Number(data.stars)}); break;
      case "unrate": await api(`${rating}/${seq}`,"DELETE"); message="已删除评分"; break;
      case "post": await api(`/works/${key}/reviews`,"POST",data); message="已发表"; break;
      case "edit": await api(review,"PATCH",data); break;
      case "erase": await api(review,"DELETE"); message="已删除短评"; break;
      case "like": await api(review+"/likes","POST"); message="已点赞"; break;
      case "unlike": await api(review+"/likes/me","DELETE"); message="已取消有用"; break;
      case "follow": await api(follow,"POST"); message="已关注"; break;
      case "unfollow": await api(follow,"DELETE"); message="已取消关注"; break;
      case "create": target="list/"+(await api("/playlists","POST",data)).playlist_id; break;
      case "add":
        await api(`/playlists/${data.playlist}/items`,"POST",{work_id:key,recommendation:data.recommendation});
        target="list/"+data.playlist; message="已加入片单"; break;
      case "description": await api(`/playlists/${key}`,"PATCH",data); break;
      case "recommendation": await api(`${items}/${work}`,"PATCH",data); break;
      case "remove": await api(`${items}/${work}`,"DELETE"); message="已移除作品"; break;
      case "drop": await api(`/playlists/${key}`,"DELETE"); target="lists"; message="已删除片单"; break;
      default: throw Error("未知操作");
    }
    if(ticket!==generation) await render();
    else if(target) await go(target,message);
    else await render(message);
  }catch(err){
    if(err.code==="AUTH_REQUIRED") await render();
    notify(err.code?err.message:"请求结果不明，请先刷新核对，再决定是否重试",true);
  }finally{ writing=false; }
}
document.addEventListener("submit",e=>{
  e.preventDefault();
  act(e.target);
});
document.addEventListener("click",e=>{
  const b=e.target.closest("button[data-action]");
  if(b) act(b);
  const link=e.target.closest("a");
  if(link && link.hash===location.hash){
    e.preventDefault();
    render("",true);
  }
});
window.addEventListener("hashchange",()=>render("",true));
window.addEventListener("pageshow",e=>{if(e.persisted) render();});
render();
