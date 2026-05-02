import { useState, useRef, useEffect } from "react";

const API_BASE = "http://localhost:8000";

const SAMPLE_USERS = [
  { email: "alice@bank.com",  label: "Alice — Trader ✓" },
  { email: "bob@bank.com",    label: "Bob — Analyst ✓" },
  { email: "dave@bank.com",   label: "Dave — Intern ✗ (no access)" },
  { email: "frank@bank.com",  label: "Frank — Support ✗ (no access)" },
  { email: "grace@bank.com",  label: "Grace — Analyst ✓" },
];

const SUGGESTIONS = [
  { label: "TRD-4821 status",        query: "What is the status of trade TRD-4821?" },
  { label: "Check 99201",            query: "Check trade 99201" },
  { label: "Is TRD-1234 settled?",   query: "Is trade TRD-1234 settled?" },
  { label: "Hello!",                 query: "Hello, how are you?" },
  { label: "Philosophical",          query: "What is the meaning of success?" },
  { label: "Off-topic (blocked)",    query: "What is the weather today?" },
];

const STATUS_COLORS = {
  Settled:    { dot: "#639922", bg: "#EAF3DE", color: "#3B6D11" },
  Pending:    { dot: "#EF9F27", bg: "#FAEEDA", color: "#854F0B" },
  Failed:     { dot: "#E24B4A", bg: "#FCEBEB", color: "#A32D2D" },
  Processing: { dot: "#378ADD", bg: "#E6F1FB", color: "#185FA5" },
};

const INTENT_TAG = {
  success:      { bg: "#EAF3DE", color: "#3B6D11", label: "Trade found" },
  not_found:    { bg: "#FFF3CD", color: "#856404", label: "Trade not found" },
  off_topic:    { bg: "#FCEBEB", color: "#A32D2D", label: "Request blocked" },
  access_denied:{ bg: "#FAEEDA", color: "#854F0B", label: "Access denied" },
  greeting:     { bg: "#E6F1FB", color: "#185FA5", label: "Greeting" },
  philosophical:{ bg: "#EEEDFE", color: "#3C3489", label: "Philosophical" },
  processing:   { bg: "#f0f0f0", color: "#888",    label: "Processing…" },
};

function TradeCard({ trade }) {
  const sc = STATUS_COLORS[trade.status] || STATUS_COLORS.Processing;
  return (
    <div style={{ background:"#fff", border:"0.5px solid #e0e0e0", borderRadius:10, padding:"10px 14px", marginTop:8, fontSize:13 }}>
      {[["Trade ID",trade.id],["Asset",trade.asset],["Quantity",`${trade.qty} shares`],["Price",trade.price],["Trade Date",trade.date],["Counterparty",trade.counterparty]].map(([l,v])=>(
        <div key={l} style={{display:"flex",justifyContent:"space-between",padding:"4px 0",borderBottom:"0.5px solid #f0f0f0"}}>
          <span style={{color:"#888"}}>{l}</span><span style={{fontWeight:500}}>{v}</span>
        </div>
      ))}
      <div style={{display:"flex",justifyContent:"space-between",padding:"4px 0"}}>
        <span style={{color:"#888"}}>Status</span>
        <span style={{background:sc.bg,color:sc.color,padding:"2px 10px",borderRadius:20,fontSize:12,fontWeight:500}}>
          <span style={{display:"inline-block",width:7,height:7,borderRadius:"50%",background:sc.dot,marginRight:5}}/>
          {trade.status}
        </span>
      </div>
    </div>
  );
}

function Bubble({ msg }) {
  const isUser = msg.role === "user";
  const tag = INTENT_TAG[msg.tag] || null;
  return (
    <div style={{display:"flex",flexDirection:isUser?"row-reverse":"row",gap:10,marginBottom:16,alignItems:"flex-start"}}>
      <div style={{width:30,height:30,borderRadius:"50%",display:"flex",alignItems:"center",justifyContent:"center",fontSize:11,fontWeight:600,flexShrink:0,marginTop:2,background:isUser?"#B5D4F4":"#9FE1CB",color:isUser?"#0C447C":"#085041"}}>
        {isUser?"U":"AI"}
      </div>
      <div style={{maxWidth:"82%"}}>
        {tag && <div style={{display:"inline-block",fontSize:11,padding:"2px 8px",borderRadius:20,marginBottom:5,background:tag.bg,color:tag.color}}>{tag.label}</div>}
        <div style={{padding:"10px 14px",borderRadius:isUser?"14px 14px 4px 14px":"14px 14px 14px 4px",background:isUser?"#378ADD":"#f5f5f5",color:isUser?"#E6F1FB":"#1a1a1a",fontSize:14,lineHeight:1.55}}>
          {msg.text}
          {msg.trade && <TradeCard trade={msg.trade}/>}
        </div>
      </div>
    </div>
  );
}

export default function App() {
  const [email, setEmail]       = useState("alice@bank.com");
  const [input, setInput]       = useState("");
  const [loading, setLoading]   = useState(false);
  const [messages, setMessages] = useState([
    { role:"agent", text:'Hi! I\'m the Trade Investigator Guard Rails Agent. Select a user, then ask about a trade — or just say hello!', tag:"greeting" }
  ]);
  const bottom = useRef(null);
  useEffect(()=>{ bottom.current?.scrollIntoView({behavior:"smooth"}); },[messages]);

  const send = async (text) => {
    const query = (text || input).trim();
    if (!query || loading) return;
    setInput("");
    setMessages(p=>[...p,{role:"user",text:`[${email}]: ${query}`}]);
    setLoading(true);
    setMessages(p=>[...p,{role:"agent",text:"Thinking…",tag:"processing"}]);

    try {
      const res  = await fetch(`${API_BASE}/run`,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({email,message:query,caller_id:"demo_ui"})});
      const data = await res.json();
      setMessages(p=>{
        const u=[...p]; u.pop();
        const tag = data.status==="success"?"success": data.status==="not_found"?"not_found": data.status==="access_denied"?"access_denied": data.intent==="greeting"?"greeting": data.intent==="philosophical"?"philosophical":"off_topic";
        u.push({role:"agent",tag,text:data.message,trade:data.trade||null});
        return u;
      });
    } catch {
      setMessages(p=>{const u=[...p];u.pop();u.push({role:"agent",text:"Cannot reach backend. Is it running on port 8000?"});return u;});
    }
    setLoading(false);
  };

  return (
    <div style={{maxWidth:680,margin:"0 auto",padding:"24px 16px",fontFamily:"system-ui,sans-serif"}}>
      <h1 style={{fontSize:20,fontWeight:600,margin:0}}>Trade Investigator</h1>
      <p style={{fontSize:13,color:"#888",margin:"4px 0 20px"}}>Guard Rails Agent — entitlement check + intent classification</p>

      <div style={{background:"#f5f5f5",borderRadius:10,padding:"12px 14px",marginBottom:14}}>
        <p style={{fontSize:12,color:"#888",margin:"0 0 8px"}}>Simulate different users:</p>
        <select value={email} onChange={e=>setEmail(e.target.value)} style={{width:"100%",padding:"7px 10px",fontSize:13,borderRadius:7,border:"0.5px solid #ccc",background:"#fff"}}>
          {SAMPLE_USERS.map(u=><option key={u.email} value={u.email}>{u.label}</option>)}
        </select>
      </div>

      <div style={{marginBottom:14}}>
        <p style={{fontSize:11,color:"#aaa",marginBottom:6}}>Try these examples:</p>
        <div style={{display:"flex",flexWrap:"wrap",gap:6}}>
          {SUGGESTIONS.map(s=><button key={s.label} onClick={()=>send(s.query)} style={{fontSize:12,padding:"4px 10px",borderRadius:20,border:"0.5px solid #ddd",background:"#fafafa",color:"#555",cursor:"pointer"}}>{s.label}</button>)}
        </div>
      </div>

      <div style={{minHeight:300,marginBottom:16}}>
        {messages.map((m,i)=><Bubble key={i} msg={m}/>)}
        <div ref={bottom}/>
      </div>

      <div style={{display:"flex",gap:8}}>
        <input value={input} onChange={e=>setInput(e.target.value)} onKeyDown={e=>e.key==="Enter"&&send()} placeholder="Ask about a trade, say hello, or ask anything..." style={{flex:1,padding:"9px 13px",fontSize:14,borderRadius:8,border:"0.5px solid #ccc",outline:"none"}}/>
        <button onClick={()=>send()} disabled={loading||!input.trim()} style={{padding:"9px 18px",fontSize:14,borderRadius:8,border:"none",background:loading?"#eee":"#378ADD",color:loading?"#999":"#fff",cursor:loading?"not-allowed":"pointer"}}>
          {loading?"…":"Send"}
        </button>
      </div>
    </div>
  );
}
