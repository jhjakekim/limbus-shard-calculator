"use client";

import { useState } from "react";
import { ArrowRight, BookOpen, Boxes, ChevronDown, CircleHelp, Clock3, Layers3, ListChecks, LogIn, Plus, Settings2, Sparkles, Swords } from "lucide-react";

type View = "home" | "calculator" | "plans";
type CalcKind = "정가만" | "4동기화까지" | "정가 + 4동기화";

const sinners = ["이상","파우스트","돈키호테","료슈","뫼르소","홍루","히스클리프","이스마엘","로쟈","싱클레어","오티스","그레고르"];

export default function Home() {
  const [view, setView] = useState<View>("home");
  const [kind, setKind] = useState<CalcKind>("정가만");
  const [target, setTarget] = useState("");
  const [sinner, setSinner] = useState("료슈");
  const [syncMode, setSyncMode] = useState<"4동기화"|"5동기화">("4동기화");
  const [thread, setThread] = useState("0");
  const [common, setCommon] = useState("0");
  const [generalBoxes, setGeneralBoxes] = useState("0");
  const [dungeonLevel, setDungeonLevel] = useState("3");
  const [dailyBonus, setDailyBonus] = useState("0");
  const [planName, setPlanName] = useState("");
  const [plans, setPlans] = useState<string[]>([]);
  const [showDungeon, setShowDungeon] = useState(false);

  const begin = (choice: CalcKind) => { setKind(choice); setView("calculator"); };

  return (
    <main className="shell">
      <header className="topbar">
        <button className="brand" onClick={() => setView("home")} aria-label="메인으로">
          <span className="brand-mark">L</span><span><b>LIMBUS</b><small>RESOURCE PLANNER</small></span>
        </button>
        <nav><button className={view === "home" ? "nav-active" : ""} onClick={() => setView("home")}>홈</button><button className={view === "plans" ? "nav-active" : ""} onClick={() => setView("plans")}>내 플랜</button></nav>
        <button className="login-button" title="로그인 연동은 후속 단계에서 연결됩니다"><LogIn size={16}/> 로그인 준비 중</button>
      </header>

      {view === "home" && <section className="hero-wrap">
        <div className="eyebrow"><span className="pulse"/> MIRROR DUNGEON TOOLKIT</div>
        <h1>필요한 자원을 계산하고,<br/><em>목표에 도달하는 경로를 계획하세요.</em></h1>
        <p className="hero-copy">정가부터 동기화까지. 거울 던전과 끈 던전 계획을 한곳에서 관리합니다.</p>
        <div className="home-grid">
          <article className="feature-card primary-card">
            <div className="card-icon"><Swords size={22}/></div><div className="card-kicker">CALCULATOR</div><h2>계산기</h2><p>목표에 맞는 계산 방식을 선택해 자원과 필요 판수를 확인합니다.</p>
            <div className="choice-list">
              {(["정가만","4동기화까지","정가 + 4동기화"] as CalcKind[]).map((choice, i) => <button key={choice} className="choice-row" onClick={() => begin(choice)}><span className="choice-index">0{i+1}</span><b>{choice}</b><ArrowRight size={17}/></button>)}
            </div>
          </article>
          <article className="feature-card plans-card">
            <div className="card-icon"><ListChecks size={22}/></div><div className="card-kicker">SAVED PLANS</div><h2>내 플랜</h2><p>만들어 둔 계산 계획을 모아보고 이어서 관리합니다.</p>
            <div className="plan-preview"><div className="preview-line"><span className="preview-dot"/><span>저장된 플랜</span><b>{plans.length}</b></div><div className="preview-line"><span className="preview-dot muted"/><span>계정 동기화</span><small>연결 예정</small></div></div>
            <button className="outline-action" onClick={() => setView("plans")}>플랜 목록 보기 <ArrowRight size={16}/></button>
          </article>
        </div>
        <div className="home-foot"><span><Boxes size={15}/> 자원 통합 관리</span><span><Clock3 size={15}/> 기간별 계획</span><span><Sparkles size={15}/> 동기화 계산 확장</span></div>
      </section>}

      {view === "calculator" && <section className="content-wrap">
        <button className="back-link" onClick={() => setView("home")}>← 메인으로</button>
        <div className="page-heading"><div><div className="eyebrow">CALCULATOR / {kind.toUpperCase()}</div><h1>{kind}</h1><p>계산에 사용할 목표와 보유 자원을 설정하세요.</p></div><span className="step-pill">설정 단계</span></div>
        <div className="workspace">
          <section className="panel">
            <div className="panel-title"><span className="section-number">01</span><div><h2>목표 설정</h2><p>계산할 목표를 지정합니다.</p></div></div>
            <label>목표 이름<input value={target} onChange={e=>setTarget(e.target.value)} placeholder="예: 료슈 성냥불"/></label>
            {kind !== "정가만" && <><label>대상 수감자<select value={sinner} onChange={e=>setSinner(e.target.value)}>{sinners.map(s=><option key={s}>{s}</option>)}</select></label><div className="segmented"><button className={syncMode==="4동기화"?"selected":""} onClick={()=>setSyncMode("4동기화")}>4동기화</button><button className={syncMode==="5동기화"?"selected":""} onClick={()=>setSyncMode("5동기화")}>5동기화</button></div></>}
            {kind !== "4동기화까지" && <div className="hint-box"><CircleHelp size={16}/> 정가 목표 선택 UI는 기존 계산기 이식 단계에서 연결됩니다.</div>}
          </section>
          <section className="panel">
            <div className="panel-title"><span className="section-number">02</span><div><h2>보유 자원</h2><p>기존 계산기 데이터 구조와 연결할 입력 영역입니다.</p></div></div>
            <div className="input-grid"><label>끈 보유량<input type="number" min="0" value={thread} onChange={e=>setThread(e.target.value)}/></label><label>공용 파편<input type="number" min="0" value={common} onChange={e=>setCommon(e.target.value)}/></label><label>일반 파편 상자<input type="number" min="0" value={generalBoxes} onChange={e=>setGeneralBoxes(e.target.value)}/></label></div>
            <div className="hint-box"><BookOpen size={16}/> 수감자별 파편 및 선택 상자 입력은 기존 정가 계산기 이식 시 동일한 데이터 항목으로 연결합니다.</div>
          </section>
          {kind !== "정가만" && <section className="panel wide-panel">
            <div className="panel-title"><span className="section-number">03</span><div><h2>끈 던전 계획</h2><p>던전 보상 계산은 추후 연결하며, 설정 UI부터 준비합니다.</p></div><span className="coming">기능 준비 중</span></div>
            <button className="accordion-trigger" onClick={()=>setShowDungeon(!showDungeon)}><span>끈 던전 설정</span><ChevronDown className={showDungeon?"rotate":""} size={18}/></button>
            {showDungeon && <div className="dungeon-settings"><label>던전 단계<select value={dungeonLevel} onChange={e=>setDungeonLevel(e.target.value)}>{[1,2,3,4,5].map(n=><option value={n} key={n}>{n}단계</option>)}</select></label><label>일일 추가 보상 사용 횟수<select value={dailyBonus} onChange={e=>setDailyBonus(e.target.value)}>{[0,1,2,3].map(n=><option value={n} key={n}>{n}회</option>)}</select></label><p className="muted-note">하루 최대 3회 · 스킵 방식 · 실제 보상량은 규칙 확정 후 계산에 반영됩니다.</p></div>}
          </section>}
          <section className="panel wide-panel save-panel">
            <div><h2>플랜 저장</h2><p>현재 입력 상태를 임시 목록에 추가합니다. 계정 연동은 후속 단계입니다.</p></div>
            <div className="save-controls"><input value={planName} onChange={e=>setPlanName(e.target.value)} placeholder="플랜 이름"/><button className="solid-action" onClick={()=>{if(planName.trim()){setPlans(p=>[...p,planName.trim()]);setPlanName("");setView("plans");}}}><Plus size={16}/> 저장</button></div>
          </section>
        </div>
      </section>}

      {view === "plans" && <section className="content-wrap">
        <button className="back-link" onClick={() => setView("home")}>← 메인으로</button>
        <div className="page-heading"><div><div className="eyebrow">YOUR WORKSPACE</div><h1>내 플랜</h1><p>저장한 계산 계획을 확인합니다.</p></div><span className="step-pill">{plans.length} PLANS</span></div>
        <div className="panel plans-list">{plans.length===0?<div className="empty-state"><div className="empty-icon"><Layers3 size={24}/></div><h2>아직 저장된 플랜이 없습니다.</h2><p>계산기를 열어 첫 번째 목표를 등록해 보세요.</p><button className="solid-action" onClick={()=>setView("home")}>계산기 선택 <ArrowRight size={16}/></button></div>:plans.map((p,i)=><div className="saved-plan" key={i}><span className="saved-plan-icon"><ListChecks size={18}/></span><div><b>{p}</b><small>임시 저장 · 이 브라우저 세션</small></div><button className="remove-button" onClick={()=>setPlans(items=>items.filter((_,idx)=>idx!==i))}>삭제</button></div>)}</div>
      </section>}
      <footer><span> LIMBUS RESOURCE PLANNER</span><span>새 웹사이트 개발 중 · 기존 계산기는 유지됩니다</span></footer>
    </main>
  );
}