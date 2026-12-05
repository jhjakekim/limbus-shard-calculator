"use client";
import { useEffect, useMemo, useState } from "react";
import { ArrowRight, Boxes, Clock3, ListChecks, LogIn, Plus, Swords, Trash2 } from "lucide-react";
type View = "home" | "calculator" | "plans";
type PlanType = "combined" | "sync" | "purchase";
type Target = { id:number; name:string; sinner:string; kind:"2성 인격"|"3성 인격"|"E.G.O"; syncLevel:number };
type SavedPlan = { id:number; name:string; planType:PlanType; targets:Target[] };
type Week = { id:number; date:string; mode:string };
const sinners=["이상","파우스트","돈키호테","료슈","뫼르소","홍루","히스클리프","이스마엘","로쟈","싱클레어","오티스","그레고르"];
const modes=["미수령","1회 몰아서","2회 분할 (2+1)","2회 분할 (1+2)","3회 각각"];
const today=()=>new Date().toLocaleDateString("en-CA");
export default function Home(){
 const [view,setView]=useState<View>("home"),[planType,setPlanType]=useState<PlanType>("purchase"),[targets,setTargets]=useState<Target[]>([{id:1,name:"",sinner:"료슈",kind:"3성 인격",syncLevel:1}]),[seq,setSeq]=useState(2);
 const [shards,setShards]=useState<Record<string,string>>(Object.fromEntries(sinners.map(s=>[s,"0"])));
 const [boxes,setBoxes]=useState("0"),[general,setGeneral]=useState("0"),[thread,setThread]=useState("0"),[common,setCommon]=useState("0"),[paid,setPaid]=useState(false);
 const [start,setStart]=useState(today()),[end,setEnd]=useState(today()),[weeks,setWeeks]=useState<Week[]>([]);
 useEffect(()=>{
  if(!start||!end||end<start){setWeeks([]);return;}
  const dates:string[]=[];
  const [sy,sm,sd]=start.split("-").map(Number);
  const [ey,em,ed]=end.split("-").map(Number);
  const cursor=new Date(sy,sm-1,sd);
  const last=new Date(ey,em-1,ed);
  while(cursor<=last){
   if(cursor.getDay()===4){
    const y=cursor.getFullYear(),m=String(cursor.getMonth()+1).padStart(2,"0"),d=String(cursor.getDate()).padStart(2,"0");
    dates.push(`${y}-${m}-${d}`);
   }
   cursor.setDate(cursor.getDate()+1);
  }
  setWeeks(current=>{
   const existing=new Map(current.map(w=>[w.date,w]));
   return dates.map(date=>{
    const previous=existing.get(date);
    return previous?{...previous}:{id:Date.parse(date),date,mode:"3회 각각"};
   });
  });
 },[start,end]);
 const [result,setResult]=useState<any>(null),[error,setError]=useState(""),[busy,setBusy]=useState(false);
 const [planName,setPlanName]=useState(""),[plans,setPlans]=useState<SavedPlan[]>([]),[editingPlanId,setEditingPlanId]=useState<number|null>(null);
 const total=useMemo(()=>targets.reduce((n,t)=>n+(t.kind==="2성 인격"?150:400),0),[targets]);
 async function calculate(){
  setBusy(true);setError("");setResult(null);
  try{
   const res=await fetch((process.env.NEXT_PUBLIC_API_URL||"http://localhost:8000")+"/calculate/shard-purchase",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({
    targets:targets.map(({name,sinner,kind})=>({name,sinner,kind})),sinner_shards:Object.fromEntries(Object.entries(shards).map(([k,v])=>[k,Math.max(0,Number(v)||0)])),
    selectable_boxes:Number(boxes)||0,general_boxes:Number(general)||0,thread:Number(thread)||0,common_shards:Number(common)||0,paid_pass:paid,start_date:start,end_date:end,weekly_bonus:weeks.map(({date,mode})=>({date,mode}))
   })});
   const data=await res.json();if(!res.ok)throw new Error(data.detail||"계산 요청 실패");setResult(data);
  }catch(e){setError(e instanceof Error?e.message:"API 연결 실패");}finally{setBusy(false);}
 }
 return <main className="shell">
  <header className="topbar"><button className="brand" onClick={()=>setView("home")}><span className="brand-mark">L</span><span><b>LIMBUS</b><small>RESOURCE PLANNER</small></span></button><nav><button onClick={()=>setView("home")}>홈</button><button onClick={()=>setView("plans")}>내 플랜</button></nav><button className="login-button"><LogIn size={16}/> 로그인 준비 중</button></header>
  {view==="home"&&<section className="hero-wrap"><div className="eyebrow">MIRROR DUNGEON TOOLKIT</div><h1>필요한 자원을 계산하고,<br/><em>목표에 도달하는 경로를 계획하세요.</em></h1><p className="hero-copy">정가부터 동기화까지. 거울 던전 계획을 한곳에서 관리합니다.</p><div className="home-grid"><article className="feature-card"><div className="card-icon"><Swords/></div><div className="card-kicker">PURCHASE + SYNC</div><h2>정가 + 동기화</h2><p>정가 목표와 목표별 동기화 단계를 함께 계획합니다.</p><button className="solid-action" onClick={()=>{setPlanType("combined");setView("calculator")}}>플랜 만들기 <ArrowRight size={16}/></button></article><article className="feature-card"><div className="card-icon"><Boxes/></div><div className="card-kicker">SYNC</div><h2>동기화</h2><p>인격/E.G.O별 동기화 목표를 설정합니다.</p><button className="outline-action" onClick={()=>{setPlanType("sync");setView("calculator")}}>플랜 만들기</button></article><article className="feature-card"><div className="card-icon"><ListChecks/></div><div className="card-kicker">PURCHASE</div><h2>정가</h2><p>목표 인격/E.G.O 정가에 필요한 자원을 계산합니다.</p><button className="outline-action" onClick={()=>{setPlanType("purchase");setView("calculator")}}>플랜 만들기</button></article><article className="feature-card"><div className="card-icon"><Clock3/></div><div className="card-kicker">SAVED PLANS</div><h2>내 플랜</h2><p>저장한 계획 {plans.length}개</p><button className="outline-action" onClick={()=>setView("plans")}>플랜 목록 보기</button></article></div><div className="home-foot"><span><Boxes size={15}/> 자원 통합 관리</span><span><Clock3 size={15}/> 기간별 계획</span></div></section>}
  {view==="calculator"&&<section className="content-wrap"><button className="back-link" onClick={()=>setView("home")}>← 메인으로</button><div className="page-heading"><div><div className="eyebrow">CALCULATOR / SHARD PURCHASE</div><h1>{planType==="combined"?"정가 + 동기화":planType==="sync"?"동기화":"정가"} 플랜</h1><p>플랜 종류는 작성 중에도 변경할 수 있어.</p></div><span className="step-pill">BETA</span></div><div className="panel plan-type-panel"><b>플랜 종류</b><div className="segmented"><button className={planType==="combined"?"selected":""} onClick={()=>setPlanType("combined")}>정가 + 동기화</button><button className={planType==="sync"?"selected":""} onClick={()=>setPlanType("sync")}>동기화</button><button className={planType==="purchase"?"selected":""} onClick={()=>setPlanType("purchase")}>정가</button></div></div><div className="workspace">
   <section className="panel"><div className="panel-title"><span className="section-number">01</span><div><h2>목표 인격 / E.G.O</h2><p>목표를 여러 개 등록하고, 동기화 포함 플랜에서는 각각 단계를 지정해.</p></div></div>
    {targets.map((t,i)=><div key={t.id}><b>목표 {i+1}</b><label>이름<input value={t.name} placeholder="예: 료슈 성냥불" onChange={e=>setTargets(a=>a.map(x=>x.id===t.id?{...x,name:e.target.value}:x))}/></label><div className="input-grid"><label>수감자<select value={t.sinner} onChange={e=>setTargets(a=>a.map(x=>x.id===t.id?{...x,sinner:e.target.value}:x))}>{sinners.map(s=><option key={s}>{s}</option>)}</select></label><label>종류<select value={t.kind} onChange={e=>setTargets(a=>a.map(x=>x.id===t.id?{...x,kind:e.target.value as Target["kind"],syncLevel:Math.min(x.syncLevel,e.target.value==="E.G.O"?4:5)}:x))}><option>2성 인격</option><option>3성 인격</option><option>E.G.O</option></select></label></div>{planType!=="purchase"&&<label>동기화 단계<select value={t.syncLevel} onChange={e=>setTargets(a=>a.map(x=>x.id===t.id?{...x,syncLevel:Number(e.target.value)}:x))}>{Array.from({length:t.kind==="E.G.O"?4:5},(_,n)=>n+1).map(level=><option key={level} value={level}>{level}동기화</option>)}</select><small className="muted-note">{t.kind==="E.G.O"?"E.G.O 최대 4동기화":"인격 최대 5동기화"}</small></label>}{targets.length>1&&<button className="remove-button" onClick={()=>setTargets(a=>a.filter(x=>x.id!==t.id))}>목표 삭제</button>}</div>)}
    <button className="outline-action" onClick={()=>{setTargets(a=>[...a,{id:seq,name:"",sinner:"료슈",kind:"3성 인격",syncLevel:1}]);setSeq(n=>n+1)}}><Plus size={15}/> 목표 추가</button>{planType!=="sync"&&<div className="hint-box">2성 150파편, 3성 인격/E.G.O 400파편 기준</div>}
   </section>
   <section className="panel"><div className="panel-title"><span className="section-number">02</span><div><h2>보유 자원</h2><p>목표 수감자의 파편과 선택 상자만 정가에 반영돼.</p></div></div><div className="input-grid">{sinners.map(s=><label key={s}>{s} 파편<input type="number" min="0" value={shards[s]} onChange={e=>setShards(a=>({...a,[s]:e.target.value}))}/></label>)}</div><div className="input-grid"><label>선택 상자<input type="number" min="0" value={boxes} onChange={e=>setBoxes(e.target.value)}/></label><label>일반 상자<input type="number" min="0" value={general} onChange={e=>setGeneral(e.target.value)}/></label><label>끈<input type="number" min="0" value={thread} onChange={e=>setThread(e.target.value)}/></label><label>공용 파편<input type="number" min="0" value={common} onChange={e=>setCommon(e.target.value)}/></label></div><div className="hint-box">일반 상자·끈·공용 파편은 별도 기록만 하고 정가 계산에서는 제외해.</div></section>
   <section className="panel wide-panel"><div className="panel-title"><span className="section-number">03</span><div><h2>기간 및 주간 추가 보상</h2><p>주차별로 수령 날짜와 방식을 직접 설정해.</p></div></div><div className="input-grid"><label>시작일<input type="date" value={start} onChange={e=>setStart(e.target.value)}/></label><label>종료일<input type="date" min={start} value={end} onChange={e=>setEnd(e.target.value)}/></label></div><div className="segmented"><button className={!paid?"selected":""} onClick={()=>setPaid(false)}>무료 패스</button><button className={paid?"selected":""} onClick={()=>setPaid(true)}>유료 패스</button></div><div className="weekly-header"><b>주간 추가 보상</b><span className="muted-note">기간 내 목요일 자동 등록 · 기본값: 3회 각각</span></div>{weeks.map((w,i)=><div className="weekly-row" key={w.id}><b>W{i+1}</b><label>날짜<input type="date" min={start} max={end} value={w.date} onChange={e=>setWeeks(a=>a.map(x=>x.id===w.id?{...x,date:e.target.value}:x))}/></label><label>방식<select value={w.mode} onChange={e=>setWeeks(a=>a.map(x=>x.id===w.id?{...x,mode:e.target.value}:x))}>{modes.map(m=><option key={m}>{m}</option>)}</select></label><button className="remove-button" onClick={()=>setWeeks(a=>a.filter(x=>x.id!==w.id))}><Trash2 size={14}/></button></div>)}</section>
   <section className="panel wide-panel"><div className="calculate-bar"><div><h2>계산 결과</h2><p>목표 총 정가 비용: {total.toLocaleString()} 파편</p></div>{planType!=="sync"&&<button className="solid-action" disabled={busy} onClick={calculate}>{busy?"계산 중...":"정가 계산하기"} <ArrowRight size={16}/></button>}</div>{planType==="sync"&&<p className="hint-box">동기화 전용 플랜의 자원·끈 계산은 다음 단계에서 연결할게. 현재는 목표와 동기화 단계를 저장할 수 있어.</p>}{planType==="combined"&&<p className="hint-box">현재 계산 결과에는 정가 계산만 반영돼. 동기화 자원 계산은 다음 단계에서 연결할게.</p>}{error&&<p className="error-message">{error} · API 서버가 실행 중인지 확인해줘.</p>}{result&&<><div className="result-grid">{[["정가 부족 파편",result.shard_shortage],["주간 보상 제외 판수",result.runs_without_weekly_bonus+"판"],["주간 보상 포함 판수",result.total_runs_with_weekly_bonus+"판"],["하루 필요 판수",result.daily_runs+"판 ("+result.exact_daily_runs.toFixed(2)+")"],["거던 모듈",result.dungeon_modules],["주간 보상 모듈",result.weekly_bonus_modules]].map(([k,v])=><div className="result-tile" key={String(k)}><small>{k}</small><strong>{typeof v === "number" ? v.toLocaleString() : v}</strong></div>)}</div><div className="result-total"><span>총 모듈 소모량</span><strong>{result.total_modules.toLocaleString()}</strong></div><p className="muted-note">하루 판수는 올림한 정수이며 괄호 안은 소수 계산값. 모듈은 (하루 정수 판수 × 기간 일수 × 5) + 주간 추가 보상 수령 횟수.</p></>}</section>
   <section className="panel wide-panel save-panel"><div><h2>{editingPlanId===null?"플랜 저장":"플랜 수정"}</h2><p>플랜 종류와 목표별 동기화 단계도 함께 저장돼.</p></div><div className="save-controls"><input value={planName} onChange={e=>setPlanName(e.target.value)} placeholder="플랜 이름"/><button className="solid-action" onClick={()=>{if(planName.trim()){const entry:SavedPlan={id:editingPlanId??Date.now(),name:planName.trim(),planType,targets:targets.map(t=>({...t}))};setPlans(a=>editingPlanId===null?[...a,entry]:a.map(p=>p.id===editingPlanId?entry:p));setEditingPlanId(null);setPlanName("");setView("plans")}}}>{editingPlanId===null?"저장":"수정 저장"}</button></div></section>
  </div></section>}
  {view==="plans"&&<section className="content-wrap"><button className="back-link" onClick={()=>setView("home")}>← 메인으로</button><div className="page-heading"><div><div className="eyebrow">YOUR WORKSPACE</div><h1>내 플랜</h1><p>현재 세션에 저장된 이름 목록이야.</p></div></div><div className="panel plans-list">{plans.length===0?<div className="empty-state"><h2>저장된 플랜이 없어.</h2><button className="solid-action" onClick={()=>{setPlanType("purchase");setView("calculator")}}>플랜 만들기</button></div>:plans.map(p=><div className="saved-plan" key={p.id}><div><b>{p.name}</b><small>{p.planType==="combined"?"정가 + 동기화":p.planType==="sync"?"동기화":"정가"} · 목표 {p.targets.length}개</small></div><div className="save-controls"><button className="outline-action" onClick={()=>{setEditingPlanId(p.id);setPlanName(p.name);setPlanType(p.planType);setTargets(p.targets.map(t=>({...t})));setSeq(Math.max(1,...p.targets.map(t=>t.id))+1);setView("calculator")}}>편집</button><button className="remove-button" onClick={()=>setPlans(a=>a.filter(x=>x.id!==p.id))}>삭제</button></div></div>)}</div></section>}
  <footer><span>LIMBUS RESOURCE PLANNER</span><span>신규 웹사이트 개발 중 · 기존 계산기는 유지됩니다</span></footer>
 </main>;
}