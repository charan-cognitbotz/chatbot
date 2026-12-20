import React,{useEffect,useRef,useState} from 'react';
import {createRoot} from 'react-dom/client';
import axios from 'axios';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import {Prism as SyntaxHighlighter} from 'react-syntax-highlighter';
import {oneDark} from 'react-syntax-highlighter/dist/esm/styles/prism';
import {FileText,Upload,Send,Plus,Copy,Check,CheckCircle,LoaderCircle,LogOut,GraduationCap,Paperclip,Trash2,Edit3,MessageSquare,X,Shield,Users,UserPlus,ArrowLeft,PanelLeftClose,PanelLeftOpen,Globe,Search} from 'lucide-react';
import './style.css';
import './admin.css';
import UserManagementPanel from './UserManagementPanel.jsx';
import LandingPage from './LandingPage.jsx';
import { LoginPage, RegisterPage, ForgotPasswordPage } from './AuthPages.jsx';
import { CognitChatLogo } from './BrandLogo.jsx';

const apiBase = import.meta.env.VITE_API_URL
  ? `${import.meta.env.VITE_API_URL.replace(/\/$/, '')}/api`
  : (import.meta.env.PROD ? 'https://cognitchat-backend.onrender.com/api' : '/api');
if (import.meta.env.DEV) console.debug('[CognitChat] API baseURL:', apiBase);
const api=axios.create({baseURL:apiBase}); const tokenKey='documind_token';
api.interceptors.request.use(c=>{const t=localStorage.getItem(tokenKey);if(t)c.headers.Authorization=`Bearer ${t}`;return c});
function CodeBlock({inline,className,children,...props}){const[copied,setCopied]=useState(false);const match=/language-(\w+)/.exec(className||'');const code=String(children).replace(/\n$/,'');if(inline||!match)return <code className="inline-code" {...props}>{children}</code>;const copy=async()=>{await navigator.clipboard.writeText(code);setCopied(true);setTimeout(()=>setCopied(false),1500)};return <div className="code-block"><div className="code-toolbar"><span>{match[1]}</span><button onClick={copy} type="button">{copied?<Check size={13}/>:<Copy size={13}/>} {copied?'Copied':'Copy code'}</button></div><SyntaxHighlighter language={match[1]} style={oneDark} customStyle={{margin:0,borderRadius:'0 0 10px 10px',background:'#0d1425'}} wrapLongLines>{code}</SyntaxHighlighter></div>}
function MarkdownAnswer({content}){return <div className="markdown-answer"><ReactMarkdown remarkPlugins={[remarkGfm]} components={{code:CodeBlock,table:({children})=><div className="table-scroll"><table>{children}</table></div>,h1:({children})=><h2>{children}</h2>,a:({children,...props})=><a {...props} target="_blank" rel="noreferrer">{children}</a>}}>{content}</ReactMarkdown></div>}

function Auth({onLogin}){
 const[mode,setMode]=useState('login'),[name,setName]=useState(''),[email,setEmail]=useState(''),[password,setPassword]=useState(''),[otp,setOtp]=useState(''),[challenge,setChallenge]=useState(''),[resetToken,setResetToken]=useState(''),[error,setError]=useState(''),[notice,setNotice]=useState(''),[busy,setBusy]=useState(false),[cooldown,setCooldown]=useState(0);
 useEffect(()=>{if(!cooldown)return;const t=setInterval(()=>setCooldown(x=>Math.max(0,x-1)),1000);return()=>clearInterval(t)},[cooldown]);
 const clear=()=>{setError('');setNotice('')};
 async function submit(e){e.preventDefault();setBusy(true);clear();try{
   if(mode==='login'){const r=await api.post('/auth/login',{email,password});localStorage.setItem(tokenKey,r.data.token);onLogin(r.data.user)}
   else if(mode==='register'){const r=await api.post('/auth/register',{name,email,password});setChallenge(r.data.challenge_id);setMode('registerOtp');setNotice(r.data.message);setCooldown(60)}
   else if(mode==='forgot'){const r=await api.post('/auth/password/forgot',{email});setChallenge(r.data.challenge_id||'');setMode('forgotOtp');setNotice(r.data.message);setCooldown(60)}
   else if(mode==='registerOtp'){const r=await api.post('/auth/register/verify',{challenge_id:challenge,otp});localStorage.setItem(tokenKey,r.data.token);setNotice(r.data.message);onLogin(r.data.user)}
   else if(mode==='forgotOtp'){const r=await api.post('/auth/password/forgot/verify',{challenge_id:challenge,otp});setResetToken(r.data.reset_token);setMode('reset');setOtp('');setNotice('Code verified. Choose a new password.')}
   else {const r=await api.post('/auth/password/reset',{reset_token:resetToken,password});setMode('login');setPassword('');setNotice(r.data.message)}
 }catch(err){setError(err.response?.data?.detail||'Unable to continue')}finally{setBusy(false)}}
 async function resend(){if(!challenge||cooldown)return;setBusy(true);clear();try{const r=await api.post('/auth/otp/resend',{challenge_id:challenge});setChallenge(r.data.challenge_id);setNotice(r.data.message);setCooldown(60)}catch(err){setError(err.response?.data?.detail||'Unable to resend code')}finally{setBusy(false)}}
 const otpMode=mode==='registerOtp'||mode==='forgotOtp';
 const title=mode==='login'?'Welcome back':mode==='register'?'Create your student account':mode==='forgot'?'Recover your account':mode==='reset'?'Choose a new password':'Verify your email';
 return <div className="auth-page"><div className="auth-card"><div className="auth-logo"><GraduationCap size={30}/><span>CognitChat <b>Powered by Cognitbotz</b></span></div><h1>{title}</h1><p>{mode==='login'?'Continue studying with your personal document assistant.':otpMode?'Enter the six-digit code sent to your email.':mode==='reset'?'Your password will be updated securely.':'Keep your documents and conversations private to your account.'}</p><form onSubmit={submit}>{mode==='register'&&<input required placeholder="Full name" value={name} onChange={e=>setName(e.target.value)}/>} {(mode==='login'||mode==='register'||mode==='forgot')&&<input required type="email" placeholder="College email" value={email} onChange={e=>setEmail(e.target.value)}/>} {(mode==='login'||mode==='register'||mode==='reset')&&<input required minLength="8" type="password" placeholder={mode==='reset'?'New password':'Password (8+ characters)'} value={password} onChange={e=>setPassword(e.target.value)}/>} {otpMode&&<input required inputMode="numeric" pattern="[0-9]{6}" maxLength="6" placeholder="6-digit OTP" value={otp} onChange={e=>setOtp(e.target.value.replace(/\D/g,''))}/>} {error&&<div className="auth-error">{error}</div>}{notice&&<div className="auth-notice">{notice}</div>}<button disabled={busy}>{busy?'Please wait…':mode==='login'?'Log in':mode==='register'?'Send verification code':mode==='forgot'?'Send reset code':mode==='reset'?'Reset password':'Verify code'}</button></form>{otpMode&&<button className="switch-auth" disabled={busy||cooldown>0} onClick={resend}>{cooldown?`Resend available in ${cooldown}s`:'Resend OTP'}</button>}{mode==='login'&&<button className="switch-auth" onClick={()=>{setMode('forgot');clear()}}>Forgot password?</button>}{!otpMode&&mode!=='reset'&&<button className="switch-auth" onClick={()=>{setMode(mode==='login'?'register':'login');clear()}}>{mode==='login'?"Don't have an account? Create one":"Already have an account? Log in"}</button>}{(otpMode||mode==='reset')&&<button className="switch-auth" onClick={()=>{setMode('login');clear()}}>Back to login</button>}</div></div>
}

function AdminPanel({onBack}){const[users,setUsers]=useState([]),[form,setForm]=useState({name:'',email:'',password:'',role:'user'}),[error,setError]=useState(''),[notice,setNotice]=useState('');
 const load=()=>api.get('/admin/users').then(r=>setUsers(r.data)).catch(e=>setError(e.response?.data?.detail||'Unable to load users'));useEffect(load,[]);
 async function add(e){e.preventDefault();setError('');if(!window.confirm('Create this user account?'))return;try{await api.post('/admin/users',form);setForm({name:'',email:'',password:'',role:'user'});setNotice('User created successfully.');load()}catch(e){setError(e.response?.data?.detail||'Unable to create user')}}
 async function save(u){const name=window.prompt('Updated name',u.name);if(name===null||!name.trim()||!window.confirm('Apply this user modification?'))return;try{await api.patch(`/admin/users/${u.user_id}`,{name:name.trim()});setNotice('User updated successfully.');load()}catch(e){setError(e.response?.data?.detail||'Unable to update user')}}
 async function toggle(u){const action=u.is_active===false?'reactivate':'restrict';if(!window.confirm(`${action==='restrict'?'Restrict':'Reactivate'} ${u.email}?`))return;try{await api.post(`/admin/users/${u.user_id}/${action}`);setNotice(`User ${action}d successfully.`);load()}catch(e){setError(e.response?.data?.detail||'Unable to change account status')}}
 return <div className="admin-page"><div className="admin-header"><button className="switch-auth" onClick={onBack}><ArrowLeft size={15}/> Back to assistant</button><div><h1><Shield size={23}/> Super Admin</h1><p>Manage account access and registration details.</p></div></div><div className="admin-grid"><section className="admin-card"><h2><UserPlus size={18}/> Add user</h2><form onSubmit={add} className="admin-form"><input required placeholder="Full name" value={form.name} onChange={e=>setForm({...form,name:e.target.value})}/><input required type="email" placeholder="Email" value={form.email} onChange={e=>setForm({...form,email:e.target.value})}/><input required minLength="8" type="password" placeholder="Temporary password" value={form.password} onChange={e=>setForm({...form,password:e.target.value})}/><select value={form.role} onChange={e=>setForm({...form,role:e.target.value})}><option value="user">Normal User</option><option value="super_admin">Super Admin</option></select><button>Create user</button></form></section><section className="admin-card admin-users"><h2><Users size={18}/> Registered users ({users.length})</h2>{error&&<div className="auth-error">{error}</div>}{notice&&<div className="auth-notice">{notice}</div>}<div className="user-table">{users.map(u=><div className="user-row" key={u.user_id}><div><strong>{u.name}</strong><small>{u.email} · {u.role||'user'} · {u.created_at?new Date(u.created_at).toLocaleDateString():''}</small></div><span className={u.is_active===false?'status restricted':'status'}>{u.is_active===false?'Restricted':'Active'}</span><button title="Modify user" onClick={()=>save(u)}><Edit3 size={14}/></button><button title={u.is_active===false?'Reactivate':'Restrict'} onClick={()=>toggle(u)}>{u.is_active===false?'Reactivate':'Restrict'}</button></div>)}</div></section></div></div>
}

function groupSessionsByDate(sessions) {
  const now = new Date();
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
  const startOfYesterday = startOfToday - 86400000;
  const startOf7Days = startOfToday - 6 * 86400000;
  const startOf30Days = startOfToday - 29 * 86400000;
  const groups = { 'Today': [], 'Yesterday': [], 'Previous 7 Days': [], 'Previous 30 Days': [], 'Older': [] };
  for (const s of sessions) {
    const raw = s.updated_at || s.created_at;
    const t = raw ? new Date(raw).getTime() : startOfToday;
    if (Number.isNaN(t) || t >= startOfToday) groups['Today'].push(s);
    else if (t >= startOfYesterday) groups['Yesterday'].push(s);
    else if (t >= startOf7Days) groups['Previous 7 Days'].push(s);
    else if (t >= startOf30Days) groups['Previous 30 Days'].push(s);
    else groups['Older'].push(s);
  }
  return Object.entries(groups).filter(([, list]) => list.length > 0);
}

function App(){const[docs,setDocs]=useState([]),[selected,setSelected]=useState([]),[attached,setAttached]=useState([]),[messages,setMessages]=useState([]),[sessions,setSessions]=useState([]),[activeSession,setActiveSession]=useState(null),[question,setQuestion]=useState(''),[busy,setBusy]=useState(false),[busyLabel,setBusyLabel]=useState('Thinking…'),[upload,setUpload]=useState(''),[user,setUser]=useState(null),[adminOpen,setAdminOpen]=useState(false),[authView,setAuthView]=useState('landing'),[authNotice,setAuthNotice]=useState(''),[sidebarCollapsed,setSidebarCollapsed]=useState(()=>localStorage.getItem('cognitchat_sidebar_collapsed')==='true'),[mobileSidebarOpen,setMobileSidebarOpen]=useState(false),[sessionQuery,setSessionQuery]=useState(''),input=useRef(),attachInput=useRef();
 const toggleSidebar=()=>{setSidebarCollapsed(c=>{const next=!c;localStorage.setItem('cognitchat_sidebar_collapsed',String(next));return next})};
 const filteredSessions=sessionQuery.trim()?sessions.filter(s=>(s.title||'New conversation').toLowerCase().includes(sessionQuery.trim().toLowerCase())):sessions;
 const groupedSessions=groupSessionsByDate(filteredSessions);
 const loadDocs=()=>api.get('/documents').then(r=>setDocs(r.data));const loadSessions=()=>api.get('/chat/sessions').then(r=>setSessions(r.data));
 useEffect(()=>{if(localStorage.getItem(tokenKey))api.get('/auth/me').then(r=>{setUser(r.data);if(r.data.role==='super_admin')setAdminOpen(true);loadDocs();loadSessions()}).catch(()=>localStorage.removeItem(tokenKey))},[]);
 if(!user){
  if(authView==='login')return <LoginPage api={api} tokenKey={tokenKey} initialNotice={authNotice} onLogin={u=>{setUser(u);if(u.role==='super_admin')setAdminOpen(true);loadDocs();loadSessions()}} onNavigate={v=>{setAuthNotice('');setAuthView(v)}}/>;
  if(authView==='register')return <RegisterPage api={api} onNavigate={v=>{setAuthNotice('');setAuthView(v)}} onRegistered={msg=>{setAuthNotice(msg);setAuthView('login')}}/>;
  if(authView==='forgot')return <ForgotPasswordPage api={api} onNavigate={v=>{setAuthNotice('');setAuthView(v)}}/>;
  return <LandingPage onNavigate={v=>{setAuthNotice('');setAuthView(v)}}/>;
 }
 if(adminOpen&&user.role==='super_admin')return <UserManagementPanel onBack={()=>setAdminOpen(false)}/>;
 async function pollDocument(id){for(let i=0;i<180;i++){await new Promise(r=>setTimeout(r,2000));try{const r=await api.get(`/documents/${id}/status`);setDocs(d=>d.map(x=>x.document_id===id?{...x,...r.data}:x));setAttached(a=>a.map(x=>x.document_id===id?{...x,...r.data}:x));if(['ready','failed'].includes(r.data.status))return}catch{return}}}
 async function uploadFile(file){setUpload(`Uploading ${file.name}…`);try{const init=await api.post('/documents/upload/init',{filename:file.name,size:file.size});let offset=0,index=0;while(offset<file.size){const end=Math.min(offset+init.data.chunk_size,file.size);const bytes=new Uint8Array(await file.slice(offset,end).arrayBuffer());let binary='';bytes.forEach(b=>binary+=String.fromCharCode(b));await api.put('/documents/upload/chunk',{upload_id:init.data.upload_id,chunk_index:index++,offset,data:btoa(binary)});offset=end;setUpload(`Uploading ${file.name} ${Math.round(offset/file.size*100)}%`)}const complete=await api.post('/documents/upload/complete',{upload_id:init.data.upload_id});setAttached(a=>[...a,{document_id:complete.data.document_id,filename:file.name,status:'processing'}]);setUpload('Processing attachment…');loadDocs();pollDocument(complete.data.document_id)}catch(err){setUpload(err.response?.data?.detail||'Upload failed')}}
 function chooseFiles(files){[...files].filter(f=>f.name.toLowerCase().endsWith('.pdf')).forEach(uploadFile)}
 async function openSession(s){const r=await api.get(`/chat/sessions/${s.session_id}`);setActiveSession(s.session_id);setMessages(r.data.messages);setAttached((s.document_ids||[]).map(id=>{const d=docs.find(x=>x.document_id===id);return d?{...d}:{document_id:id,filename:'Attached PDF',status:'ready'}}))}
 function newChat(){setActiveSession(null);setMessages([]);setAttached([]);setQuestion('')}
 async function rename(s){const title=window.prompt('Rename conversation',s.title);if(title?.trim()){await api.patch(`/chat/sessions/${s.session_id}`,{title});loadSessions()}}
 async function removeSession(s){if(!window.confirm('Delete this conversation?'))return;await api.delete(`/chat/sessions/${s.session_id}`);if(activeSession===s.session_id)newChat();loadSessions()}
 async function ask(e){e.preventDefault();if(!question.trim()||busy)return;const q=question;const ids=[...new Set([...selected,...attached.filter(x=>x.status==='ready').map(x=>x.document_id)])];const webRe=/\b(latest|recent|recently|today|tonight|yesterday|this week|this month|this year|current|currently|right now|up[- ]to[- ]date|breaking|news|headlines|weather|forecast|stock price|price of|exchange rate|live score|score of|who won|who is the current|released|release date|new version|update on|2025|2026|2027)\b/i;setBusyLabel(ids.length?'Searching PDFs…':webRe.test(q)?'Searching the web…':'Thinking…');setQuestion('');setMessages(m=>[...m,{role:'user',content:q,document_ids:ids}]);setBusy(true);try{const r=await api.post('/chat',{question:q,document_ids:ids,session_id:activeSession});setActiveSession(r.data.session_id);setMessages(m=>[...m,{role:'assistant',content:r.data.answer,sources:r.data.sources||[],web_sources:r.data.web_sources||[],mode:r.data.mode}]);loadSessions()}catch(err){setMessages(m=>[...m,{role:'assistant',content:err.response?.data?.detail||'Request failed.'}])}finally{setBusy(false)}}
 async function logout(){try{await api.post('/auth/logout')}catch{}localStorage.removeItem(tokenKey);setUser(null);setMessages([]);setSessions([]);setDocs([]);setAttached([])}
 return <div className="app">
  {mobileSidebarOpen&&<div className="sidebar-backdrop" onClick={()=>setMobileSidebarOpen(false)}/>}
  <aside className={'sidebar'+(sidebarCollapsed?' collapsed':'')+(mobileSidebarOpen?' mobile-open':'')}>
    <div className="sidebar-top">
      <div className="brand-row">
        <div className="brand" title="CognitChat">
          <CognitChatLogo size={26}/>
          {!sidebarCollapsed&&<><b>Cognit</b><span>Chat</span></>}
        </div>
        <button type="button" className="sidebar-toggle" onClick={toggleSidebar} title={sidebarCollapsed?'Expand sidebar':'Collapse sidebar'} aria-label={sidebarCollapsed?'Expand sidebar':'Collapse sidebar'}>
          {sidebarCollapsed?<PanelLeftOpen size={17}/>:<PanelLeftClose size={17}/>}
        </button>
      </div>
      <button type="button" className="new" onClick={()=>{newChat();setMobileSidebarOpen(false)}} title="New chat">
        <Plus size={18}/>{!sidebarCollapsed&&<span>New chat</span>}
      </button>
      {user.role==='super_admin'&&<button type="button" className="admin-link" onClick={()=>{setAdminOpen(true);setMobileSidebarOpen(false)}} title="Manage users">
        <Shield size={15}/>{!sidebarCollapsed&&<span>Manage users</span>}
      </button>}
    </div>
    <div className="sidebar-scroll">
      {!sidebarCollapsed?(
        <>
          <div className="sidebar-search">
            <Search size={14}/>
            <input
              type="text"
              placeholder="Search conversations…"
              value={sessionQuery}
              onChange={e=>setSessionQuery(e.target.value)}
            />
          </div>
          {groupedSessions.length===0&&<div className="sessions-empty">{sessionQuery.trim()?'No matching conversations':'No conversations yet'}</div>}
          {groupedSessions.map(([label,list])=>(
            <div className="session-group" key={label}>
              <div className="session-group-label">{label}</div>
              {list.map(s=>(
                <div className={'session '+(activeSession===s.session_id?'active':'')} key={s.session_id} title={s.title||'New conversation'} onClick={()=>{openSession(s);setMobileSidebarOpen(false)}}>
                  <MessageSquare size={15}/>
                  <span>{s.title||'New conversation'}</span>
                  <div className="session-actions">
                    <button type="button" title="Rename conversation" onClick={e=>{e.stopPropagation();rename(s)}}><Edit3 size={12}/></button>
                    <button type="button" title="Delete conversation" onClick={e=>{e.stopPropagation();removeSession(s)}}><Trash2 size={12}/></button>
                  </div>
                </div>
              ))}
            </div>
          ))}
          <div className="docs-section">
            <h4>MY DOCUMENTS <label>{docs.length}</label></h4>
            <div className="docs">
              {docs.map(d=>(
                <label className="doc" key={d.document_id} title={d.filename}>
                  <input type="checkbox" checked={selected.includes(d.document_id)} onChange={e=>setSelected(e.target.checked?[...selected,d.document_id]:selected.filter(x=>x!==d.document_id))}/>
                  <FileText size={16}/>
                  <span>{d.filename}<small>{d.status}</small></span>
                </label>
              ))}
            </div>
            <label className="upload" title="Upload study PDF">
              <Upload size={16}/> Upload study PDF
              <input ref={input} type="file" accept="application/pdf" multiple onChange={e=>chooseFiles(e.target.files)}/>
            </label>
            {upload&&<p className="upload-status">{upload}</p>}
          </div>
        </>
      ):(
        <div className="collapsed-icons">
          {sessions.slice(0,8).map(s=>(
            <button type="button" className={'collapsed-icon-btn '+(activeSession===s.session_id?'active':'')} key={s.session_id} title={s.title||'New conversation'} onClick={()=>openSession(s)}>
              <MessageSquare size={17}/>
            </button>
          ))}
          <label className="collapsed-icon-btn" title="Upload study PDF">
            <Upload size={17}/>
            <input ref={input} type="file" accept="application/pdf" multiple hidden onChange={e=>chooseFiles(e.target.files)}/>
          </label>
        </div>
      )}
    </div>
    <div className="sidebar-footer">
      <div className="profile" title={user.name||user.email||'User'}>
        <div className="profile-avatar">{(user.name?.[0]||user.email?.[0]||'?').toUpperCase()}</div>
        {!sidebarCollapsed&&<div><strong>{user.name||user.email||'User'}</strong><small>{user.role==='super_admin'?'Super Admin':'CognitChat Member'}</small></div>}
        <button type="button" onClick={logout} title="Log out" aria-label="Log out"><LogOut size={15}/></button>
      </div>
    </div>
  </aside>
  <main className="chat-main"><header><div className="header-left"><button type="button" className="mobile-menu-btn" onClick={()=>setMobileSidebarOpen(true)} aria-label="Open sidebar" title="Open sidebar"><PanelLeftOpen size={19}/></button><div><h1>{activeSession?'Continue studying':'How can I help you study?'}</h1><p>Ask anything, or attach course PDFs for grounded answers.</p></div></div><div className="pill"><CheckCircle size={15}/> Personal workspace</div></header><section className="chat">{messages.length===0?<div className="empty"><div className="hero-icon"><GraduationCap/></div><h2>Welcome to CognitChat</h2><p>Hello! Welcome to CognitChat. What would you like to explore today?</p><div className="suggestions"><button onClick={()=>setQuestion('Explain a complex topic in simple terms')}>Explain a complex topic</button><button onClick={()=>setQuestion('Summarize the selected PDF document')}>Summarize a PDF</button><button onClick={()=>setQuestion('Search for the latest AI updates today')}>Search for the latest AI updates</button><button onClick={()=>setQuestion('Generate an image of a futuristic AI workspace')}>Generate an image</button></div></div>:messages.map((m,i)=><div className={'message '+m.role} key={i}><div className="avatar">{m.role==='user'?'You':'AI'}</div><div className="message-content"><div className="bubble">{m.role==='assistant'?<MarkdownAnswer content={m.content}/>:m.content}</div>{m.sources?.length>0&&<div className="sources">{m.sources.map((s,j)=><span key={j}>{s.document_name} · p.{s.page_number}</span>)}</div>}{m.web_sources?.length>0&&<div className="web-sources">{m.web_sources.map((w,j)=><a key={j} href={w.url} target="_blank" rel="noreferrer" className="web-source-chip"><Globe size={12}/> {w.title}</a>)}</div>}{m.role==='assistant'&&<button className="copy" onClick={()=>navigator.clipboard.writeText(m.content)}><Copy size={13}/> Copy response</button>}</div></div>)}{busy&&<div className="message assistant"><div className="avatar">AI</div><div className="bubble loading"><LoaderCircle className="spin" size={18}/> {busyLabel}</div></div>}</section><form className="composer" onSubmit={ask} onDragOver={e=>e.preventDefault()} onDrop={e=>{e.preventDefault();chooseFiles(e.dataTransfer.files)}}>{attached.length>0&&<div className="attachments">{attached.map(a=><div className="attachment" key={a.document_id}><FileText size={14}/><span>{a.filename}</span><small>{a.status}</small><button type="button" onClick={()=>setAttached(x=>x.filter(y=>y.document_id!==a.document_id))}><X size={13}/></button></div>)}</div>}<div className="composer-row"><button type="button" className="attach-button" onClick={()=>attachInput.current?.click()} title="Attach PDF"><Paperclip size={19}/></button><input ref={attachInput} type="file" accept="application/pdf" multiple hidden onChange={e=>chooseFiles(e.target.files)}/><textarea rows={1} value={question} onChange={e=>{setQuestion(e.target.value);e.target.style.height='auto';e.target.style.height=Math.min(e.target.scrollHeight,160)+'px'}} placeholder="Message CognitChat…" onKeyDown={e=>{if(e.key==='Enter'&&!e.shiftKey){e.preventDefault();ask(e)}}}/><button className="send-button" disabled={!question.trim()||busy}><Send size={18}/></button></div></form></main></div>
}
createRoot(document.getElementById('root')).render(<App/>);
