/* Pure delivery rules. The UI uses separate, resumable B2 and B3 timelines.
 * A task assignment or an AI suggestion never substitutes for a platform receipt. */
const DeliveryModel = (() => {
  const people = [
    ["林夕", "交付负责人"], ["沈航", "特性工程师"], ["方乔", "质量工程师"],
    ["陆宁", "质量工程师"], ["周远", "业务 Owner"], ["陈一", "Agent 工程师"],
    ["许宁", "领域专家"], ["夏遥", "特性工程师"], ["陈柏", "特性工程师"],
  ];
  const ir = {id:"MAE-CN-IR-001", title:"告警配置增强"};
  const requirements = [
    {id:"SR-001", title:"配置录入", owner:8, dev:[1,2,3], standard:"告警配置可保存并生效"},
    {id:"SR-002", title:"规则校验", owner:7, dev:[4,5], standard:"旧版规则导入后级别保持一致"},
    {id:"SR-003", title:"结果同步", owner:1, dev:[6,7,8], standard:"配置结果同步至目标系统"},
  ];
  const activities = ["表单录入","校验规则","配置持久化","旧版规则解析","级别映射","消息封装","结果写入","状态通知"];
  const build = "R27A.2186";
  const gates = ["开发 AR 签收","接口契约","构建与制品","环境与数据","测试基线","跨 AR 联调报告"];
  const owners = [2,3];
  const jobs = [
    {sr:1, id:"Test AR-005", purpose:"回归", scope:"TC-017 与受影响的旧版导入场景", total:12, unit:"条"},
    {sr:2, id:"Test AR-006", purpose:"首测", scope:"消息写入、状态回传与异常重试", total:2, unit:"轮"},
  ];
  function create(point="B2") {
    const ready = point === "B3";
    return {
      point, handoff:ready ? "received" : "missing", runUntil:0, attempt:ready ? 1 : 0,
      report:ready ? build : "", returned:"", design:ready ? "confirmed" : "draft", decision:"",
      tasks:jobs.map((job,i)=>({owner:i ? 2 : 3, progress:ready ? job.total : i ? 0 : 8, signed:ready})),
      defectClosed:ready, acceptance:"pending", opinion:"", skill:"candidate", score:19,
      plan:{pi:"PI 04", target:"B2", lab:"LAB-03"}, trail:[], invited:false,
    };
  }
  function runnable(s,i) {
    return i === 0 || s.handoff === "received";
  }
  function accepted(s,i) {
    if (i === 0) return true;
    const t=s.tasks[i-1];
    return runnable(s,i-1) && t.progress===jobs[i-1].total && t.signed && (i!==1 || s.defectClosed);
  }
  const done = s => requirements.filter((_,i)=>accepted(s,i)).length;
  const readyForOwner = s => done(s)===requirements.length && s.acceptance!=="returned";
  const reviewed = s => ["approved","published"].includes(s.skill);
  const completeReport = s => s.report===build && ["ready","submitted","received"].includes(s.handoff);
  function taskStatus(s,i) {
    const t=s.tasks[i];
    if (t.signed) return "已签收";
    if (!runnable(s,i)) return s.handoff==="submitted" ? "待接收" : "待转测";
    if (t.progress===jobs[i].total) return i===0 && !s.defectClosed ? "待关单" : "待签收";
    return t.progress ? `执行中  ${t.progress}/${jobs[i].total}` : "待执行";
  }
  function action(s,name,value) {
    // Mutate only on a valid transition. The caller persists the resulting snapshot.
    const j = jobs[value], task = s.tasks[value];
    const reason = typeof value==="string" ? value.trim().slice(0,500) : "";
    switch (name) {
      case "invite":
        if (s.invited || s.design==="confirmed" || s.tasks[0].signed) break;
        s.invited=true; return "已邀请许宁参与兼容范围评审";
      case "comment":
        if (!s.invited || !reason || s.design==="confirmed" || s.tasks[0].signed) break;
        s.expert=reason; return "已回复兼容范围评审";
      case "rework":
        if (!reason || s.design!=="draft" || s.tasks[0].signed) break;
        s.constraint=reason;
        s.messages=[...(s.messages||[]),[reason,"已将约束加入 SR-002 草案。请复核旧版导入、字段缺失与空值三种场景，再提交质量评审。"]].slice(-10);
        return "已更新兼容风险与验证建议";
      case "revise":
        if (!reason || s.design==="confirmed" || s.tasks[0].signed) break;
        s.decision=reason; s.design="review"; s.feedback=""; return "已更新需求草案，等待质量评审";
      case "designBack":
        if (!reason || s.design!=="review") break;
        s.design="draft"; s.feedback=reason; return "已退回需求草案";
      case "approveDesign":
        if (s.design!=="review" || s.tasks[0].signed) break;
        s.design="confirmed";
        s.tasks[0].progress=0; s.defectClosed=false;
        return "已确认兼容规则，关联回归用例需重新执行";
      case "plan":
        if (!["B2","B3"].includes(value?.target) || !["LAB-03","LAB-07"].includes(value.lab) ||
            s.handoff!=="missing") break;
        s.plan.target=value.target; s.plan.lab=value.lab;
        return `已调整 SR-003 排期至 ${value.target} · ${value.lab}`;
      case "run":
        if (s.handoff!=="missing") break;
        s.handoff="running"; s.runUntil=Date.now()+2400; s.attempt++;
        return "已启动跨 AR 联调";
      case "report":
        if (s.handoff!=="running" || Date.now()<s.runUntil) break;
        s.handoff="ready"; s.runUntil=0; s.report=build;
        return "联调通过，报告已归档";
      case "submit":
        if (s.handoff!=="ready" || s.report!==build) break;
        s.handoff="submitted"; return "转测包已提交，等待质量工程师接收";
      case "return":
        if (s.handoff!=="submitted" || !reason) break;
        s.handoff="missing"; s.report=""; s.returned=reason; return "已退回沈航补充联调证据";
      case "receive":
        if (s.handoff!=="submitted" || s.report!==build) break;
        s.handoff="received"; s.returned=""; return "已接收 SR-003，可启动首测";
      case "assign": {
        const changes = Object.entries(value||{});
        if (!changes.length || changes.some(([i,who])=>!jobs[i]?.id ||
          !owners.includes(who) || s.tasks[i].signed)) break;
        for (const [i,who] of changes) s.tasks[i].owner=who;
        return changes.map(([i,who])=>`${jobs[i].id} → ${people[who][0]}`).join("，");
      }
      case "test":
        if (!Number.isInteger(value) || !j || !runnable(s,value) || task.signed || task.progress>=j.total) break;
        task.progress=value===0?j.total:task.progress+1;
        return `${j.id} 已通过 ${task.progress}/${j.total} ${j.unit}`;
      case "closeDts":
        if (s.tasks[0].progress!==jobs[0].total || s.defectClosed) break;
        s.defectClosed=true; return "DTS-001 已关闭，保留 B1 失败记录";
      case "sign":
        if (!Number.isInteger(value) || !j || taskStatus(s,value)!=="待签收" || (value===0 && s.design==="review")) break;
        if (value===0) s.design="confirmed";
        task.signed=true; return `${j.id} 已独立签收，${requirements[j.sr].id} 验收通过`;
      case "reject":
        if (!readyForOwner(s) || !reason || s.acceptance!=="pending") break;
        s.acceptance="returned"; s.opinion=reason; return "已退回交付负责人补充材料";
      case "supplement":
        if (s.acceptance!=="returned" || !reason) break;
        s.supplement=reason; s.acceptance="pending"; return "补充材料已提交业务 Owner";
      case "approve":
        if (!readyForOwner(s) || s.acceptance!=="pending") break;
        s.acceptance="accepted"; s.opinion=reason; return "业务验收已确认，待核对版本回填";
      case "writeback":
        if (s.acceptance!=="accepted") break;
        s.acceptance="recorded"; return "本条需求的交付结果已回填至 R27A";
      case "evaluation":
        if (s.skill!=="candidate" || s.score===20) break;
        s.score=20; return "已补充空值兼容规则，20 项评测通过";
      case "request":
        if (s.skill!=="candidate") break;
        s.skill="review"; return "已提交许宁复核";
      case "rejectSkill":
        if (s.skill!=="review" || !reason) break;
        s.skill="candidate"; s.review=reason; return "已退回工程团队";
      case "approveSkill":
        if (s.skill!=="review" || s.score!==20) break;
        s.skill="approved"; return "领域专家已确认适用范围";
      case "publish":
        if (s.skill!=="approved") break;
        s.skill="published"; return "失败归因 Skill v1.3 已发布";
    }
    return "";
  }
  return {people,ir,requirements,activities,build,gates,jobs,owners,create,action,
    runnable,accepted,done,readyForOwner,reviewed,completeReport,taskStatus};
})();
