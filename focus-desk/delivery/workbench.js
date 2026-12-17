/* Plain scripts keep file:// and static-server deployments equivalent. */
const Delivery = (() => {

  const M = DeliveryModel;
  const {people,ir,requirements,activities,jobs,build} = M;
  const pages = {
    team:[0,"团队空间","交付全景"], design:[1,"需求分析","需求拆分与联合评审"],
    development:[1,"个人待办","开发联调与转测"], quality:[2,"个人待办","B 版本测试"],
    acceptance:[4,"版本空间","业务验收与回填"], agent:[5,"团队空间","Agent 工程团队"],
    expert:[6,"个人待办","领域专家复核"],
  };
  const storageKey = "xingyun.delivery.v1";
  let view="team", teamTab=0, qaTab=0, agentTab=1, selected=1, filterBy="全部", qaFilter="全部";
  let timerId, current="B2", data, readError=false, roleQA=2;
  const expanded = new Set([0]);
  const drafts = new Map();
  const id = (i) => String(i).padStart(3,"0");
  const person = () => view==="quality" ? roleQA : pages[view][0];
  const mode = () => data.point;
  const key = () => storageKey+"."+current;
  function loadState() {
    try {
      const saved=JSON.parse(localStorage.getItem(key()));
      if (saved?.point===current && saved.tasks?.length===2 && saved.plan && Array.isArray(saved.trail)) return saved;
    } catch { readError=true; }
    return M.create(current);
  }
  try { current=localStorage.getItem(storageKey)==="B3" ? "B3" : "B2"; }
  catch { readError=true; }
  data=loadState();
  function storeState() {
    try {
      localStorage.setItem(key(),JSON.stringify(data));
      localStorage.setItem(storageKey,current);
      readError=false;
    } catch { readError=true; }
  }
  // Keep the assignee and the selected test activity together on reload/back.
  let jobRoute="";
  function select(target, task) {
    view=Object.hasOwn(pages,target)?target:"team";
    teamTab=0; qaTab=0; agentTab=1; filterBy=qaFilter="全部";
    jobRoute="";
    if (view==="quality") {
      selected=task==="005" ? 0 : 1;
      if (task==="005" || task==="006") jobRoute="/"+task;
      roleQA=jobRoute ? data.tasks[selected].owner : 2;
    }
  }
  function leave() {
    clearTimeout(timerId);
    document.body.classList.remove("delivery");
    $("main").classList.remove("dw");
    $("side").classList.remove("visible");
    $("detail").replaceChildren();
  }
  const nav = (target) => openDeliveryView(target);
  const face = (n,size=30) => `<span class="d-face" aria-hidden="true" style="--size:${size}px;background-position:${n%3*50}% ${Math.floor(n/3)*50}%"></span>`;
  const who = (n) => people[n].join(" · ");
  const avatars = (group) => `<span class="d-faces">${group.map(n=>face(n,31)).join("")}</span>`;
  const button = (key,copy,classes="",disabled=false,label="") =>
    `<button type="button" data-do="${esc(key)}" class="${classes}" ${disabled?"disabled":""} ${label?`aria-label="${esc(label)}" title="${esc(label)}"`:""}>${copy}</button>`;
  const action = (k,txt,disabled=false) => button(k,txt,"d-action",disabled);
  const link = (k,txt) => button(k,txt,"d-link");
  const outline = (k,txt,disabled=false) => button(k,txt,"d-outline",disabled);
  const jump = (k,txt) => link(k,txt+icon("diagonal"));
  const tool = (key,name,label) => button(key,icon(name),"d-tool",false,label);
  const badge = (txt,tone="blue") => `<span class="d-tag ${tone}">${esc(txt)}</span>`;
  const mark = (type="ok") => `<i class="d-dot ${type}" aria-hidden="true">${
    type==="ok"?icon("check"):type==="stop"?"!":type==="work"?icon("clock"):type==="lock"?icon("lock"):""}</i>`;
  const line = (text,end,ico="") => `<div class="d-line">${ico?icon(ico):""}<span>${text}</span><span class="d-end">${end}</span></div>`;
  const txt = (k,v) => line(esc(k),`<b>${esc(v)}</b>`);
  const stack = (heading,html,end="") => `<section class="d-card d-pad"><div class="d-between"><h2>${heading}</h2>${end}</div>${html}</section>`;
  const intro = (label="")=>`<div class="d-aihead">${icon("spark")}<h2>白小泽</h2>${label?`<span>${label}</span>`:""}</div>`;
  const title = (text,options="")=>`<div class="d-title d-between"><div class="d-inline">${text}</div><div class="d-inline">${options}</div></div>`;
  const tabs = (items,index,tools="")=>`<div class="d-tabs">${items.map((v,i)=>button("tab:"+i,v,i===index?"active":"")).join("")}<div class="d-end">${tools}</div></div>`;
  const drop = (key,caption,options,chosen)=>`<select class="d-select" data-picker="${key}" aria-label="${caption}">${options.map(([k,v])=>`<option value="${esc(k)}" ${k===chosen?"selected":""}>${esc(v)}</option>`).join("")}</select>`;
  const footer = (...buttons) => `<div class="d-buttons">${buttons.join("")}</div>`;
  const routeCard = (key,title,sub,n) =>button(key,`${face(n,36)}<span><b>${esc(title)}</b><small>${esc(sub)}</small></span>${icon("next")}`,"d-option");
  const shortcut = (target,subtitle="")=>routeCard("nav:"+target,pages[target][2],subtitle||who(pages[target][0]),pages[target][0]);
  const promptBox=(key,placeholder,content="")=>`<textarea data-draft="${key}" rows="3" maxlength="500" aria-label="${placeholder}" placeholder="${placeholder}">${esc(drafts.get(current+key)??content)}</textarea>`;
  const draftValue=k=>(drafts.get(current+k)||"").trim();
  const detail=(heading,body)=>modal(heading,`<div class="dw d-dialog">${body}</div>`);
  const info=(heading,body,end="")=>detail(heading,`<div class="d-block">${body}</div>${end}`);
  const evidenceLink=(key,name,copy,ic)=>line(name,jump(key,copy),ic);
  const flow=(steps)=>`<div class="d-flow">${steps.map(([text,type])=>`<span class="step ${type}">${mark(type)}${esc(text)}</span>`).join("")}</div>`;
  function log(message,by=person()) {
    data.trail.unshift({message,by,at:new Date().toLocaleTimeString("zh-CN",{hour12:false})});
    storeState();
  }
  function change(name,value) {
    const message=M.action(data,name,value);
    if (!message) {
      const error=$("delivery-error");
      if (error) error.textContent="请先补齐必要信息或检查当前步骤。";
      else notify("请先补齐必要信息或检查当前步骤");
      return false;
    }
    log(message,name==="report"?1:person());
    closeModal();
    render();
    notify(message);
    return true;
  }
  function header() {
    const active=["team","agent"].includes(view)?"team":view==="design"?"design":view==="acceptance"?"acceptance":"inbox";
    const sideItem=(key,label,img)=>`<button data-do="${key==="inbox"?"inbox":"nav:"+key}" ${key===active?'aria-current="page"':""}>
      ${icon(img)}${label}${key==="inbox"?`<span class="navCount">${todo().length}</span>`:""}</button>`;
    $("side").innerHTML=`<div class="brand row"><svg viewBox="0 0 36 36"><defs><linearGradient id="cloud" x2="1" y2="1"><stop stop-color="#4558fd"/><stop offset="1" stop-color="#8462ff"/></linearGradient></defs>
      <rect width="36" height="36" rx="10" fill="url(#cloud)"/><path fill="white" d="M11 26a6 6 0 0 1-1-12 8 8 0 0 1 16 .5 6 6 0 0 1-1 11.5h-6v-5l4-4-4-4-2 2 2 2-3 3v6Z"/></svg>行云 <i>Next</i></div>
      ${sideItem("design","新对话","plus")}
      <div class="navList"><label>工作台</label>
      ${sideItem("inbox","个人待办","clipboard")}${sideItem("team","团队空间","team")}${sideItem("acceptance","版本空间","version")}
      <label>最近对话</label>
      ${["本周交付风险","转测准备检查","B2 回归范围"].map((t,i)=>button("ask:"+i,icon("chat")+t)).join("")}
      </div>
      <div class="bottom">${["定时任务","连接器","应用中心"].map((t,i)=>button("settings:"+i,icon(["clock","link","box"][i])+t)).join("")}
      ${button("config",icon("gear")+"设置")}</div>`;
    $("head").innerHTML=`${button("menu",icon("menu"),"mobile",false,"展开或收起导航")}
      <div class="d-crumbs">${button("workspaces","MAE-CN"+icon("down"))}<span>/</span><span>R27A</span><span>/</span><b>${pages[view][1]}</b></div>
      <div class="d-end">${tool("search","search","搜索交付对象")}${tool("log","bell","查看协作记录")}
      ${button("roles",`${face(person(),30)}<strong>${who(person())}</strong>${icon("down")}`,"d-role",false,"切换作业视角")}</div>`;
  }
  function render() {
    Object.assign(paths,{
      down:"M5 9l7 7 7-7", filter:"M3 4h18l-7 8v7l-4 2v-9z",
      gear:"M9 3h6l.5 2 2 1 2-.6 2 4-1.7 1.5v2.4l1.7 1.5-2 4-2-.6-2 1L15 21H9l-.5-2-2-1-2 .6-2-4 1.7-1.5v-2.4L2.5 9l2-4 2 .6 2-1z M16 12a4 4 0 1 1-8 0 4 4 0 1 1 8 0",
      play:"M6 4v16l13-8z", back:"M15 4l-8 8 8 8", code:"M7 7l-5 5 5 5m10-10 5 5-5 5M14 4l-4 16",
      download:"M12 3v12m-5-5 5 5 5-5M4 16v4h16v-4", more:"M5 12h.1M12 12h.1M19 12h.1",
      branch:"M12 8v4m-7 4v-4h14v4M15 5a3 3 0 1 1-6 0 3 3 0 0 1 6 0M8 19a3 3 0 1 1-6 0 3 3 0 0 1 6 0M22 19a3 3 0 1 1-6 0 3 3 0 0 1 6 0",
    });
    document.body.classList.remove("personal","glass");
    document.body.classList.add("delivery");
    document.body.dataset.view="delivery";
    document.title="行云 Next · "+pages[view][2];
    clearTimeout(timerId);
    if (data.handoff==="running") {
      if (Date.now()>=data.runUntil) log(M.action(data,"report"),1);
      else timerId=setTimeout(render, data.runUntil-Date.now()+20);
    }
    header();
    $("main").className="dw";
    $("main").innerHTML=(readError?'<p role="status">此浏览器无法持久保存进度，请保持页面打开。</p>':"")+
      ({team,design,development,quality,acceptance,agent,expert})[view]();
  }


  const otherIRs=[
    {name:"统一登录认证",stage:"设计评审",count:2,items:[["SR-004","认证入口","已评审",8],["SR-005","身份校验","待评审",7]]},
    {name:"设备批量导入",stage:"开发中",count:1,items:[["SR-006","数据解析","开发中",8],["SR-007","字段映射","待开发",1]]},
  ];
  const target=()=>data.plan.target;
  const received=()=>data.handoff==="received";
  const qualityLead=()=>data.tasks[1].owner;
  function todo() {
    const items=[];
    if (!received() && data.handoff!=="submitted") items.push(["development","SR-003 · "+(data.handoff==="ready"?"提交转测包":"跨 AR 联调"),1]);
    jobs.forEach((j,i)=>{
      if (!data.tasks[i].signed) items.push(["job:"+i,j.id+" · "+j.purpose+" · "+M.taskStatus(data,i),data.tasks[i].owner]);
    });
    if (data.design==="review") items.unshift(["reviewDesign","评审兼容范围与回归用例",2]);
    if (data.feedback && data.design==="draft") items.unshift(["design","修改兼容规则与验收条件",1]);
    if (data.invited&&!data.expert&&data.design!=="confirmed") items.push(["expert","兼容规则评审",6]);
    if (data.acceptance==="returned") items.push(["supplement","补充业务验收资料",0]);
    if (data.acceptance==="accepted") items.push(["writeback","核对版本回填",0]);
    if (data.acceptance==="pending" && M.readyForOwner(data)) items.push(["acceptance","确认业务验收",4]);
    if (data.skill==="review") items.push(["expert","失败归因 Skill 复核",6]);
    if (data.skill==="approved") items.push(["agent","发布失败归因 Skill",5]);
    return items;
  }
  function handoffLabel() {
    return {missing:"缺联调报告",running:"联调中",ready:"待提交",submitted:"待接收",received:"已接收"}[data.handoff];
  }
  function insight() {
    const reg=data.tasks[0].signed ? "SR-002 已验收。" : "SR-002 回归可继续。";
    if (data.acceptance==="returned") return ["业务 Owner 已退回验收材料，请核对意见。","supplement","补充材料"];
    if (data.acceptance==="accepted") return ["业务验收已通过，请核对需求平台与版本计划。","writeback","核对回填"];
    if (data.acceptance==="recorded") return ["本需求已回填至 R27A，其他需求仍在推进。","nav:acceptance","查看交付"];
    if (M.readyForOwner(data)) return ["3 项 SR 均已验收，TR5 质量评估通过，待业务 Owner 确认。","nav:acceptance","查看验收"];
    if (data.handoff==="missing") return [`SR-003 联调受阻，影响 ${target()} 首测。${reg}`,"nav:development","协调联调"];
    if (data.handoff==="running") return ["SR-003 正在联调，等待 AgentSpace 回传报告。","nav:development","查看联调"];
    if (data.handoff==="ready") return ["联调报告已回传，转测准备 6/6。请核对当前构建。","nav:development","提交准备"];
    if (data.handoff==="submitted") return [`SR-003 转测包已提交，待${people[qualityLead()][0]}接收。${reg}`,"job:1","查看转测包"];
    return [`${target()} 首测已接收。${reg}`,"job:"+(data.tasks[1].signed?0:1),"查看测试"];
  }
  const srName=(r,photo=true)=>`<span class="d-sr">${photo?face(r.owner):""}<span><b>${r.id}</b><span>${r.title}</span></span></span>`;
  function trackRow(r,i) {
    const accepted=M.accepted(data,i), hand=i!==2||received();
    const test=i===0?"B1 通过":(i===1?"B2 回归":target()+" 首测");
    const state=i===0?"":accepted?"通过":!hand || !data.tasks[i-1].progress?"待"+test.slice(3):["待签收","待关单"].includes(M.taskStatus(data,i-1))?M.taskStatus(data,i-1):test.slice(3)+"中";
    const testLabel=i===0?test:accepted?test+"通过":test.slice(0,3)+state;
    const point=(key,text,tone)=>button(key,`${mark(tone)}<span>${text}</span>`,"d-node "+tone);
    return `<div class="d-track ${i===2&&!accepted?"focus":""}">
      ${button("sr:"+i,srName(r),"d-sr-button")}
      ${point("dev:"+i,`开发 ${r.dev.length}/${r.dev.length}`,"ok")}
      ${point(i<2?"sr:"+i:data.handoff==="submitted"?"job:1":"nav:development",hand?"已接收":handoffLabel(),hand?"ok":data.handoff==="missing"?"stop":"work")}
      ${point(i?"job:"+(i-1):"sr:0",testLabel,accepted?"ok":!hand?"wait":"work")}
      ${point("sr:"+i,accepted?"已验收":"待验收",accepted?"ok":"wait")}
    </div>`;
  }
  function showIR(i) {
    const open=expanded.has(i), other=otherIRs[i-1];
    const head=`<b class="d-blue">MAE-CN-IR-${id(i+1)}</b><h3>${other?.name||ir.title}</h3>`;
    const status=other ? badge(other.stage, i===2?"amber":"blue") :
      data.handoff==="missing"?badge("1 项阻塞","red"):badge(M.done(data)+" / 3 已验收","green");
    const summary=other?`<span class="d-segments">${[0,1,2,3].map(n=>`<i class="${n<other.count?"filled":""}"></i>`).join("")}</span>`:`<span class="d-dim">目标 ${target()}</span>`;
    const top=`<div class="d-irhead">${button("expand:"+i,icon(open?"down":"next")+head+status+summary,"d-ir-toggle")}${tool("more:"+i,"more","需求操作")}</div>`;
    let body="";
    if (open&&other) body=other.items.map(([code,name,status,n])=>line(`${code}　${name}`,`${face(n,24)}${people[n][0]} ${badge(status)}`)).join("");
    if (open&&!other) {
      const [hint,cmd,label]=insight();
      body=`<div class="d-track legend"><span>系统需求</span><span>PI 开发</span><span>G4 整体转测</span><span>B 版本测试</span><span>验收</span></div>
        ${requirements.map(trackRow).join("")}
        <div class="d-callout">${intro()}<span>${hint}</span>${outline(cmd,label+icon("arrow"))}</div>`;
    }
    return `<section class="d-card d-ir ${open?"expanded":""}">${top}${body}</section>`;
  }
  function calendar() {
    const weeks=["12/07 - 12/11","12/14 - 12/18","12/21 - 12/25"];
    return `<section class="d-card d-calendar">
      <div class="d-between"><h3>交付计划</h3>${link("plan",target()+" · SR-003 首测"+icon("next"))}</div>
      <div class="d-weeks"><span></span>${weeks.map(w=>`<small>${w}</small>`).join("")}
        ${button("plan",data.plan.pi)}${["设计基线","集成联调","版本冻结"].map((v,i)=>button("milestone:"+i,v)).join("")}
        ${button("schedule","周度测试")}${["B1 首测","B2 回归与首测","B3 收敛"].map((v,i)=>button("week:"+i,i===1&&target()==="B3"?"B2 回归":i===2&&target()==="B3"?"B3 首测与收敛":v)).join("")}
        <i class="d-today ${mode()==="B3"?"late":""}"><b>今天</b></i>
      </div>
    </section>`;
  }
  function workload() {
    const pending=todo();
    const team=[0,1,2,3,4,6,7,8];
    const hours=[26,44,32,28,12,20,30,24];
    return stack("成员负载",`<p class="d-dim">PI 04　·　每人每周可用 40 小时</p>`+team.map((n,i)=>{
      const tasks=pending.filter(t=>t[2]===n);
      const load=n===1&&M.completeReport(data)?30:hours[i];
      return `<div class="d-person">${face(n,34)}<b>${who(n)}</b><span class="d-grow">${tasks.map(([ref,t])=>link(inboxKey(ref),t)).join("")||["跟踪交付风险","整理开发证据","测试基线维护","复核历史场景","核对业务范围","设计评审","规则校验","配置录入"][i]}</span>
        <progress max="40" value="${load}"></progress>${badge(load+" / 40 h",load>40?"red":"blue")}</div>`;
    }).join(""),outline("plan","调整计划"));
  }
  function dependencies() {
    return stack("协作依赖",requirements.map((r,i)=>`<div class="d-dep">
      ${button("sr:"+i,srName(r),"d-sr-button")}${flow([
        ["开发签收","ok"],[i===2?handoffLabel():"已接收",i!==2||received()?"ok":data.handoff==="missing"?"stop":"work"],
        [i?M.taskStatus(data,i-1):"B1 通过",M.accepted(data,i)?"ok":i===2&&!received()?"wait":"work"],
        ["业务验收",["accepted","recorded"].includes(data.acceptance)?"ok":"wait"]])}
      ${link(i===2&&!received()?"nav:development":i?"job:"+(i-1):"sr:0","查看详情")}</div>`).join("")+
      `<div class="d-callout">${intro()}${insight()[0]}</div>`);
  }
  function team() {
    const name=button("teams","特性交付小队"+icon("down"),"d-h1");
    const filter=button("filter",icon("filter")+(filterBy==="全部"?"筛选":filterBy),"d-plain");
    return title(`${name}${avatars([8,0,7,2])}${link("members","8 人")}`,outline("schedule",data.plan.pi+icon("down"))+action("plan",icon("calendar")+"调整计划"))+
      tabs(["交付全景","成员负载","协作依赖"],teamTab,teamTab===0?filter:"")+
      (teamTab===1?workload():teamTab===2?dependencies():
        `<div class="d-stack">${[0,1,2].filter(i=>filterBy==="全部" || filterBy===["有阻塞","设计评审","开发中"][i]&&(i!==0||data.handoff==="missing")).map(showIR).join("")||stack("没有匹配的需求",link("filter","调整筛选"))}${calendar()}</div>`);
  }


  function development() {
    const state=data.handoff, has=M.completeReport(data), missing=state==="missing", active=state==="running";
    const steps=[["系统设计","ok"],["并行开发","ok"],["自验证","ok"],["跨 AR 联调",has?"ok":"work"],["整体转测",received()?"ok":has?"work":"lock"]];
    const dev=stack("开发活动",requirements[2].dev.map(n=>button("ar:"+n,`${icon("branch")}<b>Dev AR-${id(n)}</b><span>${activities[n-1]}</span>${mark()}<span class="d-dim">MR !${220+n}</span>`,"d-ar")).join(""),'<b class="d-green">3/3 已签收</b>');
    const note=active?"正在验证消息写入与状态回传，完成后自动归档。":has?"12 项联调场景已通过，报告与当前构建一致。":"已核对 3 个 AR 的接口和构建，待执行端到端联调。";
    const run=`<section class="d-card d-tint d-pad">
      <div class="d-between">${intro(has?"联调通过":active?"联调中":"联调准备完成")}${jump("runLog","AgentSpace")}</div>
      <p role="status">${note}</p>${data.returned&&!has?`<p class="d-danger">退回原因　${esc(data.returned)}</p>`:""}
      <section class="d-card d-list">${line("验证场景","消息写入 → 状态回传","route")}${line("联调环境",data.plan.lab+" · 已就绪","box")}${line("构建版本",build,"cube")}</section>
      ${footer(outline("runLog","查看方案"),has?action("proof:5","查看联调报告"):action("run",icon("play")+(active?"联调中…":"启动联调"),active))}
      </section>`;
    const submit=state==="submitted"||received() ? action("job:1",received()?"查看测试进展":"查看待接收任务") :
      action("submit",(has?"":icon("lock"))+"提交转测包",!has);
    const checklist=stack("G4　整体转测",`<progress value="${has?6:5}" max="6"></progress>
      <div class="d-checks">${M.gates.map((g,i)=>{
        const ok=i<5||has;
        return button("proof:"+i,`${icon(["code","branch","cube","box","file","file"][i])}${g}<span class="d-end">${mark(ok?"ok":"stop")}${ok?"已完成":active?"执行中":"缺失"}</span>`,ok?"d-green-end":"d-issue");
      }).join("")}</div>
      <div class="d-receiver"><h2>${received()?"已接收":"下一位接收人"}</h2>
      <div class="d-between"><div class="d-inline">${face(qualityLead(),38)}<div>${who(qualityLead())}<small>${target()} 首测</small></div></div>${submit}</div></div>`,
      `<b class="d-green">${has?6:5}/6</b>`);
    return title(tool("nav:team","back","返回交付全景")+`<h1>SR-003　结果同步</h1>`+badge(missing?"转测受阻":handoffLabel(),missing?"red":has?"green":"amber"),
      link("nav:design",ir.id+"　/　"+ir.title))+
      flow(steps)+`<div class="d-duo d-development"><div class="d-stack">${dev}${run}</div>${checklist}</div>`;
  }
  function testActions(i) {
    const t=data.tasks[i],whoAssigned=roleQA===t.owner;
    if (!whoAssigned) return action("job:"+i,"转到"+people[t.owner][0]+"的待办"+icon("arrow"));
    if (t.signed) return outline("sr:"+(i+1),"查看签收记录");
    if (!M.runnable(data,i)) {
      if (data.handoff==="submitted") return outline("return","退回补充")+action("receive","确认接收");
      return outline("nav:development","查看联调进度")+action("receive","确认接收",true);
    }
    if (t.progress<jobs[i].total) return action("test:"+i,i===0?"完成剩余回归":t.progress?"执行第 2 轮":"执行第 1 轮");
    if (i===0 && !data.defectClosed) return action("closeDts","确认关闭 DTS-001");
    if (i===0 && data.design==="review") return action("reviewDesign","先评审设计变更");
    return action("sign:"+i,"签收测试活动");
  }
  function testDetail(i) {
    const t=data.tasks[i], j=jobs[i], proof=M.completeReport(data);
    const pack=i?stack("SR-003　转测包 "+badge(proof?"G4　6/6":"G4　5/6",proof?"green":"amber"),
      evidenceLink("proof:2","构建版本",build,"cube")+evidenceLink("proof:0","开发签收","3/3 已签收","clipboard")+
      evidenceLink("proof:5","联调报告",proof?"12 项通过":"待补齐","file")+
      evidenceLink("proof:4","用例基线","TMSS · V3","file")+
      `<div class="d-env">${mark()} 环境已就绪　·　${data.plan.lab}</div>`,
      `<span class="d-dim">${received()||data.handoff==="submitted"?"沈航 提交":"等待沈航提交"}</span>`):
      stack("SR-002　缺陷追溯",evidenceLink("defect","B1 首测","TC-017 失败","risk")+
        evidenceLink("defect","产品问题","DTS-001 · "+(data.defectClosed?"已关闭":"待验证"),"file")+
        evidenceLink("defect","修复版本","MR !238 · R27A.2185","cube")+
        txt("B2 回归",t.progress+" / 12 条通过"),link("nav:agent","归因复盘"));
    const msg=i?(proof?"已核对构建与联调报告，建议优先验证状态回传。":"联调报告尚未提交，可提前准备场景和用例。"):"保留 B1 原始失败记录，复测 TC-017 和旧版规则导入场景。";
    const advice=`<section class="d-card d-tint d-pad">${intro(j.purpose+"建议")}
      <p>${t.signed?"独立质量结论已提交，相关记录可在版本空间核对。":msg}</p>
      <div class="d-card d-list">${txt(j.purpose+"范围",i?"18 条用例":"12 条用例")}
      ${txt("执行计划",i?"2 轮":"1 轮")}${M.runnable(data,i)?txt("已通过",`${t.progress}/${j.total} ${j.unit}`):""}</div>
      ${footer(testActions(i))}</section>`;
    return `<div class="d-duo d-qdetail">${pack}${advice}</div>`;
  }
  function quality() {
    const heading=title(`<h1>${target()==="B3"?"滚动":"B2"} 测试工作台</h1><span class="d-dim">${target()==="B3"?"12/14 - 12/25":"12/14 - 12/18"}</span>`,
      action("assign",icon("plus")+"下发测试任务",data.tasks.every(t=>t.signed)))+
      tabs(["批次任务","测试设计","缺陷与回归"],qaTab,qaTab?"":button("qaFilter",icon("filter")+(qaFilter==="全部"?"筛选":qaFilter)));
    if (qaTab===1) return heading+stack("风险与用例基线",
      txt("需求",ir.id+"　"+ir.title)+txt("风险评估","高 · 历史数据兼容性")+txt("测试设计","HTSM · 异常路径与边界值")+
      jobs.map((j,i)=>line(j.id+" · "+j.scope,jump("job:"+i,i?"V3 · 18 条 · 2 轮":"V2 · 12 条 · 1 轮"))).join("")+
      footer(outline("nav:design","联合评审"),action("reviewDesign","查看变更")));
    if (qaTab===2) return heading+stack("DTS-001　旧版规则级别丢失",defect()+footer(outline("nav:agent","查看误判复盘"),action("job:0","查看回归")));
    const ids=[0,1].filter(i=>qaFilter==="全部"||jobs[i].purpose===qaFilter);
    if (!ids.includes(selected)) selected=ids[0]??0;
    const table=ids.map(i=>{
      const t=data.tasks[i], j=jobs[i];
      return `<div class="d-testrow ${i===selected?"focus":""}">
        ${button("select:"+i,srName(requirements[j.sr],false),"d-sr-button")}
        <b>${j.id}</b>${badge((target()==="B3"?(i?"B3 ":"B2 "):"")+j.purpose,i?"mint":"blue")}
        <span class="d-inline">${face(t.owner,27)}${people[t.owner][0]}</span>
        <span class="d-status ${t.signed?"closed":""}">${M.taskStatus(data,i)}</span>
        ${link("select:"+i,i?"查看转测包":"查看回归")}</div>`;
    }).join("");
    return heading+`<section class="d-card d-test">
      <div class="d-inline">${icon("down")}<b class="d-blue">${ir.id}</b><h3>${ir.title}</h3>${badge(ids.length+" 项任务")}</div>
      <div class="d-testrow legend"><span>系统需求</span><span>测试活动</span><span>验证目的</span><span>责任人</span><span>当前状态</span><span>操作</span></div>
      ${table}${testDetail(selected)}</section>`;
  }
  function defect() {
    return txt("B1 · TC-017","期望 CRITICAL，实测为空")+txt("原始归因","脚本问题 · 人工已纠正")+
      txt("定位","SR-002 / Dev AR-005 / Test AR-005")+txt("修复","MR !238 · 已通过增量自验证")+
      txt("B2 · R27A.2185",data.tasks[0].progress+" / 12 条通过")+txt("DTS-001",data.defectClosed?"已关闭":"待回归确认");
  }
  const accepted=()=>["accepted","recorded"].includes(data.acceptance);
  function acceptance() {
    const ready=M.readyForOwner(data), signed=accepted(), written=data.acceptance==="recorded";
    const state=({pending:ready?"待业务验收":"等待 SR 验收",returned:"待补充",accepted:"待版本回填",recorded:"已回填"})[data.acceptance];
    const standards=requirements.map((r,i)=>{
      const ok=M.accepted(data,i);
      return `<div class="d-standard">${mark(ok?"ok":"wait")}<div class="d-grow"><h3>${r.standard}</h3>
        <span class="d-dim">${r.id}　·　${i===0?"B1 首测通过":(i===1?"B2 回归":target()+" 首测")+(ok?"通过":"待确认")}</span></div>
        ${jump(i===1?"defect":"sr:"+i,i===1?"DTS-001 "+(data.defectClosed?"已关闭":"待关闭"):"查看证据")}</div>`;
    }).join("");
    const summary=stack("业务验收标准",standards+
      `<div class="d-summary d-tint"><div class="d-between">${intro("交付摘要")}${jump("tr5","查看 B3 收敛报告")}</div>
      <p>${M.done(data)} 项标准已验证。${data.defectClosed?"B1 发现的规则兼容问题已在 B2 回归通过。":"B1 发现的规则兼容问题尚未关闭。"}</p></div>`,jump("nav:design","查看原始需求"));
    const decision=stack("交付确认",[1,2,0].map((n,i)=>line(`${face(n,32)}${who(n)}`,badge(i===0?"✓ 开发完成":M.done(data)<3?"待确认":i===1?"✓ 质量通过":"✓ 已确认",!i||M.done(data)===3?"green":"amber"))).join("")+
      line("遗留风险",M.done(data)===3?'<b class="d-green">无未决项</b>':link("nav:team","查看未完成项"))+
      `<label class="d-label">验收意见</label>`+(signed||data.acceptance==="returned"?`<p class="d-dim">${esc(data.opinion||"业务标准均已满足")}</p>`:promptBox("opinion","填写业务验收意见…"))+
      (data.supplement?`<p>补充材料　${esc(data.supplement)}</p>`:"")+
      (signed?footer(outline("log","交付记录"),written?link("nav:team","交付全景"):action("writeback","查看回填任务")):
        data.acceptance==="returned"?footer(action("supplement","查看补充任务")):
          footer(outline("reject","退回补充",!ready),action("approve","确认验收",!ready)))+
      `<small>${written?"R27A 已收到本需求的交付结果":ready?"验收后回填需求和版本状态":"需完成全部签收和质量确认"}</small>`);
    return title(tool("nav:team","back","返回交付全景")+`<h1>${ir.title}</h1><span class="d-dim">${ir.id}</span>`+badge(state,signed?"green":"amber"),
      outline("export",icon("download")+"导出交付报告"))+
      flow([["需求基线","ok"],[`${M.done(data)} 项 SR 已验收`,M.done(data)===3?"ok":"work"],["TR5 质量评估",M.done(data)===3?"ok":"wait"],["业务验收",signed?"ok":ready?"current":"wait"],["版本回填",written?"ok":"wait"]])+
      `<div class="d-duo d-accept">${summary}${decision}</div>`;
  }


  function design() {
    const final=data.design==="confirmed"||data.tasks[0].signed;
    const teamPrompt=`<div class="d-thread">
      <div class="d-message">分析需求，给出 SR 拆分和验证建议。</div>
      <div class="d-inline">${intro()}${mark()}</div><p>已关联需求基线、历史设计和代码仓。</p>
      <section class="d-card d-list">
      ${line("需求分析 Agent",jump("analysis:0","3 个场景"),"file")}
      ${line("代码分析 Agent",jump("analysis:1","2 个接口"),"code")}
      ${line("测试设计 Agent",jump("analysis:2","1 项风险"),"shield")}</section>
      <p>${final?"已完成兼容范围评审，关联需求与测试基线可追溯。":"旧版规则的兼容范围需要你和质量工程师确认。"}</p>
      ${jump("analysis:3","查看运行记录")}
      ${(data.messages||[]).map(([q,a])=>`<div class="d-message">${esc(q)}</div><p>${esc(a)}</p>`).join("")}</div>`;
    const doc=`<div class="d-pad d-card d-doc">
      <div class="d-between"><div class="d-inline">${icon("file")}<h2>${final?"需求基线":"需求拆分草案"}</h2>${badge(data.decision?"V2":"V1")}</div>${button("reviewers",avatars([1,2])+"共同评审")}</div>
      <div class="d-criteria legend"><span>系统需求</span><span>建议验收标准</span></div>
      ${requirements.map((r,i)=>button("sr:"+i,`<b>${r.id}　${r.title}</b><span>${r.standard}${i===1?icon("chat"):""}</span>`,"d-criteria "+(i===1&&!final?"risk-row":""))).join("")}
      <h3>${final?"评审结论":"待确认事项"}</h3><div class="d-note">
      <div class="d-inline">${face(2)}${who(2)}</div><p>旧版规则缺少级别时，是否保留原值？</p>
      ${line(data.constraint?"建议覆盖旧版导入、字段缺失与空值三种场景。":"建议增加空值兼容用例。","","lightbulb")}
      ${data.constraint?`<p>补充约束　${esc(data.constraint)}</p>`:""}
      ${data.expert?`<p>许宁　${esc(data.expert)}</p>`:""}${data.decision?`<p>沈航　${esc(data.decision)}</p>`:final?"<p>保留原值，回归覆盖空值与旧版格式。</p>":""}
      ${data.feedback?`<p>退回意见　${esc(data.feedback)}</p>`:""}</div>
      ${!final?link(data.invited?"nav:expert":"invite",data.invited?"查看专家评审":icon("plus")+"邀请领域专家"):""}
      ${footer(final?action("nav:team","查看交付全景"):data.design==="review"?action("reviewDesign","转到质量评审"):outline("adjust","退回调整")+action("revise","回复并更新草案"))}
    </div>`;
    return `<div class="d-duo d-design"><section class="d-convo"><h1>${ir.title}</h1><p class="d-dim">${ir.id}</p>${teamPrompt}
       <div class="d-composer">${promptBox("ask","继续追问或补充约束…")}
       <div class="d-between">${button("sources",icon("paper")+"关联依据")}${button("send",icon("up"),"d-action",false,"发送")}</div></div>
       </section>${doc}</div>`;
  }
  function answer(q) {
    if (/缺陷|DTS|回归|失败|TC-017/i.test(q)) return `TC-017 在 B1 失败，修复版本 R27A.2185。B2 已通过 ${data.tasks[0].progress}/12 条，DTS-001 ${data.defectClosed?"已关闭":"待验证"}。`;
    if (/联调|转测|SR-003|同步|构建/i.test(q)) return `SR-003 ${handoffLabel()}。当前构建 ${build}，环境 ${data.plan.lab}。${insight()[0]}`;
    if (/兼容|空值|规则|SR-002/i.test(q)) return data.decision||"建议保留旧值，补充缺失字段与空值两组用例。请与质量工程师共同确认。";
    if (/风险|交付|进度|验收/.test(q)) return insight()[0];
    return "当前可查询交付风险、转测准备、规则兼容和回归范围。需要更改业务约束时，请在需求拆分草案中提交评审。";
  }
  function agent() {
    const reviewed=M.reviewed(data),published=data.skill==="published";
    const caption=published?"已发布":reviewed?"已复核":data.skill==="review"?"等待复核":"待专家复核";
    const header=title(button("teams","Agent 工程团队"+icon("down"),"d-h1")+avatars([5,6,7,8]),outline("analysis:3","查看 AgentSpace"+icon("diagonal")))+
      tabs(["运行质量","问题复盘","能力资产"],agentTab);
    if (agentTab===0) return header+stack("归因评测",txt("通过率",data.score*5+"%")+txt("运行状态","工具调用完整 · 无平台异常")+
      txt("人工介入","TC-017 失败归因纠正")+footer(link("tab:1","查看复盘")));
    if (agentTab===2) return header+stack("失败归因 Skill",txt("已发布",published?"v1.3":"v1.2")+txt("v1.3",caption)+
      txt("适用范围","告警配置 · 旧版规则导入")+footer(outline("diff","查看差异"),link("tab:1","问题复盘")));
    const trace=[
      [icon("box"),"测试分析 Agent","初判为脚本问题，建议重跑。"],
      [face(2,40),who(2),"核对原始日志，确认为产品问题。"],
      [icon("branch"),who(1),"修复旧版规则映射，"+(data.tasks[0].progress===12?"B2 回归通过。":"等待 B2 回归结果。")],
      [mark(),"平台团队","运行正常，工具调用完整。"],
    ];
    return header+`<section class="d-card d-pad">
      <div class="d-between"><div class="d-inline">${icon("down")}<h2><span class="d-blue">TC-017</span>　失败归因偏差</h2>${badge(caption,reviewed?"green":"amber")}</div>
      ${jump("defect","SR-002　/　DTS-001")}</div><p class="d-dim">${ir.title}　·　B1 首测　·　来自方乔的反馈</p>
      <div class="d-duo d-review"><section><div class="d-between"><h2>作业轨迹</h2>${jump("analysis:3","运行记录")}</div>
      ${trace.map(([img,n,t])=>`<div class="d-trace"><div>${img}</div><div><h3>${n}</h3><span>${t}</span></div></div>`).join("")}</section>
      <section class="d-tint d-pad">${intro("改进建议")}<p>归因前先核对需求基线和字段映射，避免误判为脚本问题。</p>
      <div class="d-card d-list">${txt("关联能力","失败归因 Skill")}${txt("候选版本","v1.3")}${txt("离线评测",data.score+"/20 通过")}</div>
      <div class="d-inline">${face(6,32)}${who(6)}${badge(caption,reviewed?"green":"amber")}</div>
      ${data.review?`<p>复核意见　${esc(data.review)}</p>`:""}
      ${footer(outline("diff","查看差异"),published?link("tab:2","查看资产"):reviewed?action("publish","发布 v1.3"):data.skill==="review"?action("nav:expert","查看复核任务"):action("request","发起复核"))}
      <small>${icon("lock")} 专家确认后方可发布</small></section></div>
      </section>`;
  }
  function expert() {
    return title("<h1>专项评审</h1>",outline("nav:agent","Agent 工程团队"))+`<div class="d-stack">`+
      stack("失败归因 Skill · v1.3",txt("适用范围","告警配置增强 · 规则兼容性分析")+txt("离线评测",`${data.score}/20 项通过`)+
        (data.score<20?"<p>未通过用例：旧版字段为空。需工程团队补充规则并重新评测。</p>":"")+
        footer(outline("diff","查看差异"),data.skill==="review"?outline("rejectSkill","退回改进")+action("approveSkill","确认适用范围",data.score!==20):link("nav:agent",M.reviewed(data)?"已复核 · 查看发布状态":"等待工程团队提交"))) +
      stack("SR-002 · 旧版规则兼容范围",`<p>旧版规则缺少级别时，是否保留原值？</p>`+
        (data.invited&&!data.expert&&data.design!=="confirmed"?promptBox("comment","填写专家意见")+footer(action("comment","提交评审意见")):txt("意见",data.expert||"暂无评审请求"))+
        link("nav:design","查看需求草案"))+"</div>";
  }


  function inboxKey(k) { return k.includes(":") || !Object.hasOwn(pages,k)?k:"nav:"+k; }
  function inbox() {
    const items=todo();
    const mine=items.filter(([, ,n])=>n===person());
    const rest=items.filter(([, ,n])=>n!==person());
    const cards=list=>list.map(([k,t,n])=>routeCard(inboxKey(k),t,who(n),n)).join("");
    detail("个人待办",`<h3>待我处理 · ${mine.length}</h3>`+
      (cards(mine)||'<p class="d-dim">当前无需你处理。</p>')+
      (rest.length?`<h3>协作跟踪 · ${rest.length}</h3>${cards(rest)}`:"")+
      "<h3>专业作业</h3>"+["development","quality","expert"].map(v=>shortcut(v)).join(""));
  }
  function scenarios() {
    detail("交付时点",["B2","B3"].map((p,i)=>routeCard("point:"+p,p+(i?" · 业务验收":" · 并行验证")+(p===current?"　当前":""),i?"质量评估与业务验收":"联调转测、首测及修复回归",i?4:0)).join("")+
      `<p class="d-dim">每个时点独立保存操作进度。</p>`+footer(outline("reset","重置当前时点")));
  }
  function positions() {
    return Object.keys(pages).map(v=>routeCard("nav:"+v,who(pages[v][0]),pages[v][2],pages[v][0])).join("");
  }
  function search(q) {
    const list=[
      ["nav:team",ir.id+" "+ir.title,0],["nav:design","需求评审 兼容性",1],
      ...requirements.map((r,i)=>["sr:"+i,r.id+" "+r.title,r.owner]),
      ...otherIRs.map((r,i)=>["more:"+(i+1),"MAE-CN-IR-"+id(i+2)+" "+r.name,0]),
      ...activities.map((t,i)=>["ar:"+(i+1),"Dev AR-"+id(i+1)+" "+t+" MR !"+(221+i),1]),
      ...jobs.map((j,i)=>["job:"+i,j.id+" "+j.purpose+" "+(i?target():"B2"),data.tasks[i].owner]),
      ["defect","DTS-001 · TC-017 · 旧版规则导入  MR !238",3],
      ["nav:development",build+" 联调报告",1],["nav:agent","失败归因 Skill",5],
    ];
    $("d-results").innerHTML=list.filter(([,txt,n])=>(txt+who(n)).toLowerCase().includes(q.toLowerCase().trim()))
      .map(([k,t,n])=>routeCard(k,t,who(n),n)).join("")||"<p>未找到匹配的交付对象</p>";
  }
  function plan() {
    const locked=data.handoff!=="missing";
    info("调整计划",txt("当前需求","SR-003 · 结果同步")+txt("开发迭代","PI 04 · 集成联调")+
      (locked?txt("首测安排",target()+" · "+data.plan.lab)+"<p>联调已启动，当前构建和环境已锁定。</p>":
        line("目标批次",drop("batch","目标批次",[["B2","B2 · 12/14 - 12/18"],["B3","B3 · 12/21 - 12/25"]],target()))+
        line("联调环境",drop("lab","联调环境",["LAB-03","LAB-07"].map(t=>[t,t]),data.plan.lab))+
        '<p class="d-dim">调整只影响结果同步首测，SR-002 按 B2 回归。</p>'),
      footer(outline("schedule","查看双线计划"),locked?link("nav:development","联调详情"):action("savePlan","确认调整")));
  }
  function jobPanel() {
    info("下发测试任务",`<h3>${ir.id} · ${ir.title}</h3>`+
      jobs.map((j,i)=>{
        const t=data.tasks[i],ref=requirements[j.sr];
        return `<div class="d-line"><label><input type="checkbox" value="${i}" name="job" ${t.signed?"disabled":"checked"}> ${ref.id}　${ref.title}
          <small>${i?target():"B2"} · ${j.id} · ${j.purpose}</small></label>
          ${t.signed?badge("已签收","green"):drop("assignee"+i,j.id+" 责任人",M.owners.map(n=>[n,people[n][0]]),t.owner)}</div>`;
      }).join("")+'<div id="delivery-error" role="alert"></div>',footer(action("issue","确认下发")));
  }
  function actionDialog(k,label,hint,cta) {
    detail(label,`<p>${hint}</p>${promptBox(k,"填写处理意见")}<div id="delivery-error" role="alert"></div>${footer(action("reason:"+k,cta))}`);
    $("detail").querySelector("textarea").focus();
  }
  function srPanel(i) {
    const r=requirements[i];
    info(r.id+"　"+r.title,txt("上级需求",ir.id)+txt("验收标准",r.standard)+txt("特性工程师",people[r.owner][0])+
      txt("验证批次",["B1 首测","B1 首测 → B2 回归",target()+" 首测"][i])+
      txt("质量结论",M.accepted(data,i)?"已通过":M.taskStatus(data,i-1))+
      (i?txt("测试活动",jobs[i-1].id):txt("测试活动","Test AR-001、002 · 已签收"))+
      (i===1?txt("缺陷",data.defectClosed?"DTS-001 已关闭":"TC-017 · 待关闭"):"")+
      `<h3>开发签收</h3>`+r.dev.map(n=>line("Dev AR-"+id(n)+"　"+activities[n-1],jump("ar:"+n,"MR !"+(220+n)))).join(""),
      footer(i===2?outline("nav:development","联调转测"):"",i?action("job:"+(i-1),"查看测试活动"):action("nav:acceptance","查看业务验收")));
  }
  function proof(i) {
    const descriptions=[
      "Dev AR-006、007、008 均已签收。代码检视、UT、自验证与 MR 已归档。",
      "消息写入及状态回传接口均使用 V3，字段与依赖检查通过。",
      "构建关联 MR !226、!227、!228，代码与制品已固化。",
      data.plan.lab+" 已就绪。测试数据覆盖正常、超时和重试场景。",
      "TMSS · V3，18 条用例，2 轮首测，关联 Test AR-006。",
      M.completeReport(data)?"12 项全部通过，覆盖消息写入、回传及异常重试。":"当前构建尚无有效的联调报告。"];
    info(M.gates[i],txt("交付对象","SR-003 · "+build)+txt("来源",["CodeHub","设计平台","流水线","环境管理","TMSS","AgentSpace"][i])+
      (i===5?txt("联调轮次",String(data.attempt)):"")+`<p>${descriptions[i]}</p>`,footer(outline("nav:development","开发签收与联调"),action("job:1","查看测试活动")));
  }
  function exportReport() {
    const text=[ir.id+"　"+ir.title,"R27A · "+mode(),...requirements.map((r,i)=>`${r.id}　${r.standard}　${M.accepted(data,i)?"验收通过":"待验收"}`),
      ...jobs.map((j,i)=>`${j.id}　${i?target():"B2"}　${j.purpose}　${people[data.tasks[i].owner][0]}　${M.taskStatus(data,i)}`),
      "DTS-001　"+(data.defectClosed?"已关闭":"待验证"),"SR-003　"+build+"　"+handoffLabel(),
      "质量结论　"+(M.done(data)===3?"通过":"待确认"),"业务验收　"+({pending:"待确认",returned:"已退回",accepted:"已确认",recorded:"已回填"})[data.acceptance],
      "验收意见　"+data.opinion,...data.trail.map(t=>`${t.at}　${who(t.by)}　${t.message}`)].join("\r\n");
    const a=document.createElement("a");
    a.href=URL.createObjectURL(new Blob(["\ufeff",text],{type:"text/plain;charset=utf-8"}));
    a.download=ir.id+"-交付报告.txt"; a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1000);
  }
  function handle(cmd) {
    const [k,v]=cmd.split(":"),i=Number(v);
    const picker=name=>$("detail").querySelector(`[data-picker="${name}"]`).value;
    switch (k) {
      case "nav": return nav(v);
      case "menu": return $("side").classList.toggle("visible");
      case "legacy": return go(+v);
      case "settings": return go(6+i);
      case "config": return detail("设置",routeCard("points","交付时点与进度",mode()+" · 查看或重置当前进度",0)+
        routeCard("roles","切换作业视角",who(person()),person())+routeCard("workspaces","切换工作区","MAE-CN / R27A",4)+routeCard("log","操作记录","查看交付与协作记录",1));
      case "workspaces": return detail("切换工作区",shortcut("team","MAE-CN · R27A")+
        routeCard("legacy:0","Orbit NetManager","工作台与最近对话",0)+
        routeCard("legacy:2","研发与测试团队","测试计划、需求质量与派单",2)+routeCard("legacy:3","版本计划","需求追溯与缺陷跟踪",4));
      case "roles": return detail("切换作业视角",positions()+footer(outline("points","切换交付时点")));
      case "teams": return detail("团队空间",shortcut("team","特性交付小队")+shortcut("agent")+routeCard("legacy:2","Orbit NetManager","研发与测试团队",2));
      case "inbox": return inbox();
      case "log": return detail("协作记录",data.trail.map(t=>line(esc(t.message),`${people[t.by][0]}　${t.at}`)).join("")+
        line("B1 · TC-017 失败","质量工程师")+line("MR !238 · 自验证通过","特性工程师")+footer(outline("points","切换交付时点")));
      case "points": return scenarios();
      case "point":
        current=v; data=loadState(); storeState(); return nav(v==="B3"?"acceptance":"team");
      case "reset": return detail("重置 "+current+" 进度",`<p>清除当前时点的任务操作和意见。其他时点保留。</p>`+footer(outline("points","取消"),action("resetNow","确认重置")));
      case "resetNow":
        data=M.create(current); storeState(); drafts.clear(); expanded.add(0); return nav("team");
      case "search":
        detail("搜索交付对象",'<input id="d-search" type="search" placeholder="需求、活动、缺陷或责任人" aria-label="搜索编号"><div id="d-results"></div>');
        search(""); return $("d-search").focus();
      case "members": teamTab=1; break;
      case "tab":
        if (view==="team") teamTab=i;
        if (view==="quality") qaTab=i;
        if (view==="agent") agentTab=i;
        break;
      case "filter": case "qaFilter": {
        const items=k==="filter"?["全部","有阻塞","设计评审","开发中"]:["全部","回归","首测"];
        return detail("筛选",items.map(t=>button("filterBy:"+t,t+(t===(k==="filter"?filterBy:qaFilter)?"　✓":""),"d-option")).join(""));
      }
      case "filterBy": if (view==="team") filterBy=v; else qaFilter=v; break;
      case "expand": expanded.has(i)?expanded.delete(i):expanded.add(i); break;
      case "more":
        if (i) return detail(otherIRs[i-1].name,txt("目标版本","R27A")+otherIRs[i-1].items.map(([code,name,status,n])=>txt(code+" · "+name,people[n][0]+" · "+status)).join(""));
        return detail(ir.title,shortcut("design")+shortcut("development")+shortcut("quality")+shortcut("acceptance")+shortcut("agent")+footer(outline("points","切换交付时点")));
      case "plan": return plan();
      case "savePlan": return change("plan",{target:picker("batch"),lab:picker("lab")});
      case "schedule": return detail("PI 04 · 双线计划",calendar()+footer(outline("points","切换交付时点")));
      case "milestone": return info(["设计基线","集成联调","版本冻结"][i],txt("迭代","PI 04")+txt("计划日期",["12/11","12/18","12/25"][i]),footer(shortcut(["design","development","acceptance"][i])));
      case "week": return info("B"+(i+1)+" 测试计划",txt("范围",["SR-001 与 SR-002 首测","SR-002 回归"+(target()==="B2"?"、SR-003 首测":""),(target()==="B3"?"SR-003 首测、":"")+"遗留收敛与质量评估"][i]),footer(action(["defect","nav:quality","tr5"][i],"查看详情")));
      case "sr": case "dev": return srPanel(i);
      case "proof": return proof(i);
      case "ar": return info("Dev AR-"+id(i)+"　"+activities[i-1],txt("系统需求",requirements.find(r=>r.dev.includes(i)).id)+txt("CodeHub","MR !"+(220+i))+txt("开发签收","检视、UT、自验证均已完成")+txt("构建",i>=6?build:"R27A.2185"),footer(link("nav:team","返回交付全景")));
      case "runLog": return info("AgentSpace · 联调方案",txt("环境",data.plan.lab)+txt("构建",build)+txt("依赖","Dev AR-006 → 007 → 008")+
        txt("验证范围","写入 4 项、回传 5 项、异常重试 3 项")+txt("执行结果",M.completeReport(data)?"12/12 通过":handoffLabel()),footer(link("proof:5","查看报告")));
      case "job": return openDeliveryView("quality",id(i+5));
      case "select": selected=i; break;
      case "assign": return jobPanel();
      case "issue": return change("assign",Object.fromEntries([...$("detail").querySelectorAll('input[name="job"]:checked')].map(el=>[el.value,+picker("assignee"+el.value)])));
      case "return": return actionDialog(k,"退回转测包","说明缺失的证据，沈航将收到处理意见。","确认退回");
      case "reject": return actionDialog(k,"退回补充","说明需要补充的业务验收依据。","退回负责人");
      case "supplement":
        if (view!=="team") nav("team");
        return actionDialog(k,"补充验收资料",esc(data.opinion),"重新提交");
      case "reason":
        if (change(v,draftValue(v))) drafts.delete(current+v);
        return;
      case "approve":
        if (change(k,draftValue("opinion"))) drafts.delete(current+"opinion");
        return;
      case "writeback":
        if (view!=="team") nav("team");
        return info("核对版本回填",txt("业务验收",accepted()?"已确认":"尚未确认")+txt("交付对象",ir.id)+txt("目标版本","R27A"),footer(action("record","确认回填")));
      case "record": return change("writeback");
      case "export": return exportReport();
      case "tr5": return info("B3 · TR5 质量评估",txt("SR 验收",M.done(data)+" / 3")+txt("DTS-001",data.defectClosed?"已关闭":"未关闭")+txt("质量结论",M.done(data)===3?"已通过":"待补齐"),footer(outline("points","切换交付时点"),action("nav:team","查看交付全景")));
      case "defect": return info("TC-017 · 失败与回归",defect(),footer(outline("nav:agent","误判复盘"),action("job:0","查看回归")));
      case "ask": {
        const q=["本周交付风险","转测准备检查","B2 回归范围"][i];
        return info(q,`<p>${esc(answer(q))}</p>`,footer(action(["nav:team","nav:development","job:0"][i],"查看详情")));
      }
      case "send": {
        const q=draftValue("ask");
        if (!q) return $("main").querySelector("textarea").focus();
        data.messages=[...(data.messages||[]),[q,answer(q)]].slice(-10); drafts.delete(current+"ask"); storeState();
        render(); const thread=document.querySelector(".d-thread"); thread.scrollTop=thread.scrollHeight; return;
      }
      case "sources": return detail("关联依据",txt("需求",ir.id)+txt("历史设计","告警配置 · V2")+txt("代码仓","告警服务 / 规则解析")+shortcut("team"));
      case "analysis": return info(["需求分析","代码分析","测试设计","AgentSpace · 运行记录"][i],
        [requirements.map(r=>txt(r.title,r.standard)).join(""),txt("写入接口","配置持久化")+txt("通知接口","状态回传"),txt("风险","旧版配置可能缺失级别")+txt("建议","增加空值兼容场景"),
        view==="agent"?txt("测试分析","TC-017 · 初判脚本问题")+txt("日志核对","DTS-001 · 产品问题")+txt("平台团队","工具调用完整"):txt("需求分析","3 个场景")+txt("代码分析","2 个接口")+txt("测试设计","1 项风险")][i]);
      case "reviewers": return detail("共同评审",shortcut("design")+shortcut("quality")+shortcut("expert"));
      case "adjust": return actionDialog("rework","退回调整","填写需要补充的约束，由白小泽重新分析兼容风险。","更新分析");
      case "revise": return actionDialog("revise","更新兼容规则","说明对缺失级别的处理和对应的验收条件。","提交质量评审");
      case "reviewDesign":
        if (view!=="quality" || roleQA!==2) {nav("quality"); qaTab=1; render();}
        return info("SR-002 · 兼容规则评审",txt("特性工程师意见",data.decision||"尚未提交调整")+txt("影响范围","Test AR-005 的 12 条用例需重新验证"),
          data.design==="review"?footer(outline("designBack","退回调整"),action("approveDesign","确认基线并重测")):footer(link("nav:design","查看需求")));
      case "designBack": return actionDialog(k,"退回设计","请说明需要调整的兼容规则。","确认退回");
      case "comment": return change(k,draftValue("comment"));
      case "diff": return info("失败归因 Skill · 版本差异",txt("v1.2","优先判断脚本错误")+txt("v1.3","先核对基线、字段映射和空值")+txt("评测结果",data.score+"/20 项通过"),
        footer(view==="agent"&&data.skill==="candidate"&&data.score<20?action("evaluation","补充空值规则并重测"):link("nav:agent","查看复盘")));
      case "rejectSkill": return actionDialog(k,"退回工程团队","说明评测或适用范围问题。","退回改进");
      default: return change(k,i);
    }
    closeModal(); render();
  }
  document.addEventListener("click",event=>{
    if (!document.body.classList.contains("delivery")) return;
    const item=event.target.closest("button[data-do]");
    if (!item || item.disabled) return;
    if (item.dataset.do!=="menu") $("side").classList.remove("visible");
    handle(item.dataset.do);
  });
  document.addEventListener("input",event=>{
    const el=event.target;
    if (el.dataset.draft) drafts.set(current+el.dataset.draft,el.value);
    if (el.id==="d-search") search(el.value);
  });
  document.addEventListener("keydown",event=>{
    if (event.key==="Enter" && !event.isComposing && !event.shiftKey && event.target.dataset?.draft==="ask") {
      event.preventDefault(); handle("send");
    }
  });
  window.addEventListener("storage",event=>{
    if (event.key!==key()) return;
    data=loadState();
    if (document.body.classList.contains("delivery")) {
      closeModal(); render(); notify("已同步其他页面的交付进展");
    }
  });
  return {route:()=>view+jobRoute, select, leave, render};

})();
