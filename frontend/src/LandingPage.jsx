import React, { useState } from 'react';
import {
  FileText, MessageSquare, Sparkles, Upload, Search, BookOpen,
  Layers, FileCheck, Shield, Lock, Users, CheckCircle, ArrowRight,
  Menu, X, GraduationCap, Paperclip, Send
} from 'lucide-react';
import './landing.css';
import { CognitChatLogo } from './BrandLogo.jsx';

export default function LandingPage({ onNavigate }) {
  const [menuOpen, setMenuOpen] = useState(false);

  const scrollTo = (id) => {
    setMenuOpen(false);
    const el = document.getElementById(id);
    if (el) el.scrollIntoView({ behavior: 'smooth' });
  };

  return (
    <div className="lp-root">
      {/* 1. Navigation Bar */}
      <header className="lp-nav-wrap">
        <nav className="lp-nav">
          <a href="#home" className="lp-brand" onClick={(e) => { e.preventDefault(); scrollTo('home'); }}>
            <CognitChatLogo size={34} />
            <span className="lp-brand-text">Cognit<span>Chat</span></span>
          </a>

          <div className={`lp-nav-links ${menuOpen ? 'open' : ''}`}>
            <a href="#home" onClick={(e) => { e.preventDefault(); scrollTo('home'); }}>Home</a>
            <a href="#features" onClick={(e) => { e.preventDefault(); scrollTo('features'); }}>Features</a>
            <a href="#how-it-works" onClick={(e) => { e.preventDefault(); scrollTo('how-it-works'); }}>How It Works</a>
            <a href="#about" onClick={(e) => { e.preventDefault(); scrollTo('about'); }}>About</a>
            <div className="lp-nav-actions-mobile">
              <button type="button" className="lp-btn-ghost" onClick={() => onNavigate('login')}>Sign In</button>
              <button type="button" className="lp-btn-primary" onClick={() => onNavigate('register')}>Get Started</button>
            </div>
          </div>

          <div className="lp-nav-actions">
            <button type="button" className="lp-btn-ghost" onClick={() => onNavigate('login')}>Sign In</button>
            <button type="button" className="lp-btn-primary" onClick={() => onNavigate('register')}>Get Started</button>
          </div>

          <button
            type="button"
            className="lp-menu-toggle"
            aria-label="Toggle navigation"
            onClick={() => setMenuOpen((o) => !o)}
          >
            {menuOpen ? <X size={22} /> : <Menu size={22} />}
          </button>
        </nav>
      </header>

      {/* 2. Hero Section */}
      <section id="home" className="lp-hero">
        <div className="lp-hero-glow lp-glow-1" />
        <div className="lp-hero-glow lp-glow-2" />
        <div className="lp-container lp-hero-grid">
          <div className="lp-hero-copy">
            <div className="lp-badge">
              <Sparkles size={14} /> Ask Anything. Understand Everything.
            </div>
            <h1>Your Documents. Your Questions. One Intelligent AI.</h1>
            <p>
              Upload your PDFs, ask questions in natural language, get answers from your documents, search for up-to-date information and generate images using AI.
            </p>
            <div className="lp-hero-cta">
              <button type="button" className="lp-btn-primary lp-btn-lg" onClick={() => onNavigate('login')}>
                Start Chatting <ArrowRight size={18} />
              </button>
              <button type="button" className="lp-btn-outline lp-btn-lg" onClick={() => scrollTo('features')}>
                Explore Features
              </button>
            </div>
            <div className="lp-hero-trust">
              <span><CheckCircle size={15} /> Page-level citations</span>
              <span><CheckCircle size={15} /> Multi-PDF workspaces</span>
              <span><CheckCircle size={15} /> Private &amp; secure</span>
            </div>
          </div>

          <div className="lp-hero-visual">
            <div className="lp-float-card lp-float-pdf-1">
              <FileText size={16} className="lp-icon-blue" />
              <div>
                <strong>Operating_Systems_Ch4.pdf</strong>
                <small>42 pages · Indexed</small>
              </div>
            </div>
            <div className="lp-float-card lp-float-pdf-2">
              <FileText size={16} className="lp-icon-violet" />
              <div>
                <strong>ML_Lecture_Notes.pdf</strong>
                <small>18 pages · Ready</small>
              </div>
            </div>

            <div className="lp-chat-mock">
              <div className="lp-mock-header">
                <span className="lp-dot red" />
                <span className="lp-dot yellow" />
                <span className="lp-dot green" />
                <span className="lp-mock-title">CognitChat · Study Session</span>
              </div>
              <div className="lp-mock-body">
                <div className="lp-mock-msg user">
                  Summarize deadlock prevention methods from my OS notes.
                </div>
                <div className="lp-mock-msg ai">
                  <p>
                    Deadlock prevention ensures at least one of the four Coffman conditions cannot hold:
                  </p>
                  <ul>
                    <li><strong>Mutual Exclusion:</strong> Avoid locking shareable resources.</li>
                    <li><strong>Hold &amp; Wait:</strong> Request all resources upfront.</li>
                    <li><strong>Circular Wait:</strong> Impose a strict ordering on resource types.</li>
                  </ul>
                  <div className="lp-mock-citations">
                    <span>Operating_Systems_Ch4.pdf · p.14</span>
                    <span>Operating_Systems_Ch4.pdf · p.15</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 3. How It Works */}
      <section id="how-it-works" className="lp-section">
        <div className="lp-container">
          <div className="lp-section-head">
            <span className="lp-eyebrow">How It Works</span>
            <h2>From dense PDFs to clear answers in three steps</h2>
            <p>Designed for students, researchers, and anyone studying complex documents.</p>
          </div>
          <div className="lp-steps-grid">
            <div className="lp-step-card">
              <div className="lp-step-num">01</div>
              <div className="lp-step-icon"><Upload size={22} /></div>
              <h3>Start or Upload</h3>
              <p>Start a conversation or upload one or multiple PDF documents.</p>
            </div>
            <div className="lp-step-card">
              <div className="lp-step-num">02</div>
              <div className="lp-step-icon"><MessageSquare size={22} /></div>
              <h3>Ask or Request</h3>
              <p>Ask a question in natural language, search the web, or request an image.</p>
            </div>
            <div className="lp-step-card">
              <div className="lp-step-num">03</div>
              <div className="lp-step-icon"><BookOpen size={22} /></div>
              <h3>Receive Answers</h3>
              <p>Receive a clear AI response with relevant information and page citations.</p>
            </div>
          </div>
        </div>
      </section>

      {/* 4. Features */}
      <section id="features" className="lp-section lp-section-alt">
        <div className="lp-container">
          <div className="lp-section-head">
            <span className="lp-eyebrow">Features</span>
            <h2>Everything you need to study smarter</h2>
            <p>Built around grounded retrieval and clean conversational AI.</p>
          </div>
          <div className="lp-features-grid">
            <div className="lp-feature-card">
              <div className="lp-feature-icon"><Sparkles size={20} /></div>
              <h3>AI Conversations</h3>
              <p>Have natural conversations and get clear, helpful responses powered by fast AI.</p>
            </div>
            <div className="lp-feature-card">
              <div className="lp-feature-icon"><FileText size={20} /></div>
              <h3>PDF Chat</h3>
              <p>Upload documents and ask questions based on their content with page-level citations.</p>
            </div>
            <div className="lp-feature-card">
              <div className="lp-feature-icon"><Search size={20} /></div>
              <h3>Live Web Search</h3>
              <p>Retrieve current information from the internet with clickable source links.</p>
            </div>
            <div className="lp-feature-card">
              <div className="lp-feature-icon"><Layers size={20} /></div>
              <h3>AI Image Generation</h3>
              <p>Generate images based on user descriptions directly inside your conversations.</p>
            </div>
            <div className="lp-feature-card">
              <div className="lp-feature-icon"><FileCheck size={20} /></div>
              <h3>Smart Document Understanding</h3>
              <p>Extract and understand information from uploaded documents, including scanned PDFs.</p>
            </div>
            <div className="lp-feature-card">
              <div className="lp-feature-icon"><BookOpen size={20} /></div>
              <h3>Conversation History</h3>
              <p>Access previous conversations whenever needed, organized neatly by date.</p>
            </div>
          </div>
        </div>
      </section>

      {/* 5. Product Preview */}
      <section className="lp-section">
        <div className="lp-container">
          <div className="lp-section-head">
            <span className="lp-eyebrow">Product Preview</span>
            <h2>A focused workspace built for deep study</h2>
            <p>Keep your chat history, PDF library, and grounded AI answers in one place.</p>
          </div>
          <div className="lp-preview-frame">
            <aside className="lp-preview-sidebar">
              <div className="lp-preview-brand"><CognitChatLogo size={24} /> <strong>Cognit</strong><span>Chat</span></div>
              <div className="lp-preview-new">+ New chat</div>
              <div className="lp-preview-label">RECENT CHATS</div>
              <div className="lp-preview-session active">OS Deadlock Revision</div>
              <div className="lp-preview-session">ML Gradient Descent</div>
              <div className="lp-preview-label">MY DOCUMENTS</div>
              <div className="lp-preview-doc"><CheckCircle size={13} /> Operating_Systems_Ch4.pdf</div>
              <div className="lp-preview-doc"><CheckCircle size={13} /> ML_Lecture_Notes.pdf</div>
            </aside>
            <div className="lp-preview-main">
              <div className="lp-preview-topbar">
                <div>
                  <strong>Continue studying</strong>
                  <small>Ask anything, or attach course PDFs for grounded answers.</small>
                </div>
                <span className="lp-preview-pill">Personal workspace</span>
              </div>
              <div className="lp-preview-chat">
                <div className="lp-mock-msg user">Compare batch vs stochastic gradient descent from my ML notes.</div>
                <div className="lp-mock-msg ai">
                  <p><strong>Batch Gradient Descent</strong> computes the gradient using the entire dataset per step, giving stable convergence. <strong>Stochastic Gradient Descent (SGD)</strong> updates weights using one sample at a time, making it faster on large datasets.</p>
                  <div className="lp-mock-citations">
                    <span>ML_Lecture_Notes.pdf · p.7</span>
                    <span>ML_Lecture_Notes.pdf · p.9</span>
                  </div>
                </div>
              </div>
              <div className="lp-preview-composer">
                <span className="lp-preview-attach"><Paperclip size={15} /></span>
                <span className="lp-preview-input">Message your college assistant…</span>
                <span className="lp-preview-send"><Send size={15} /></span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 6. Security and Privacy */}
      <section id="about" className="lp-section lp-section-alt">
        <div className="lp-container">
          <div className="lp-section-head">
            <span className="lp-eyebrow">Security &amp; Privacy</span>
            <h2>Your documents stay yours</h2>
            <p>Every account is isolated with strict authentication and user-scoped retrieval.</p>
          </div>
          <div className="lp-security-grid">
            <div className="lp-security-item">
              <Users size={20} />
              <div>
                <h4>Individual user accounts</h4>
                <p>Personal profiles with email OTP verification.</p>
              </div>
            </div>
            <div className="lp-security-item">
              <MessageSquare size={20} />
              <div>
                <h4>Private conversations</h4>
                <p>Chat sessions and history are scoped strictly to your account.</p>
              </div>
            </div>
            <div className="lp-security-item">
              <Lock size={20} />
              <div>
                <h4>Secure authentication</h4>
                <p>Hashed passwords and token-based session management.</p>
              </div>
            </div>
            <div className="lp-security-item">
              <Shield size={20} />
              <div>
                <h4>Protected document access</h4>
                <p>Vector search is filtered by user ID so others never see your PDFs.</p>
              </div>
            </div>
            <div className="lp-security-item">
              <CheckCircle size={20} />
              <div>
                <h4>User access management</h4>
                <p>Role-based access control with dedicated Super Admin oversight.</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 7. Frequently Asked Questions */}
      <section className="lp-section">
        <div className="lp-container">
          <div className="lp-section-head">
            <span className="lp-eyebrow">FAQ</span>
            <h2>Frequently Asked Questions</h2>
            <p>Quick answers about CognitChat, your documents, and privacy.</p>
          </div>
          <div className="lp-features-grid">
            <div className="lp-feature-card">
              <h3>What file types are supported?</h3>
              <p>You can upload text-based and scanned PDFs. CognitChat extracts text and uses OCR when needed.</p>
            </div>
            <div className="lp-feature-card">
              <h3>Are my documents private?</h3>
              <p>Yes. Every account has isolated storage and user-scoped vector retrieval so others cannot access your PDFs.</p>
            </div>
            <div className="lp-feature-card">
              <h3>Can I chat without uploading a PDF?</h3>
              <p>Yes. You can use CognitChat for normal AI conversations or live web search anytime.</p>
            </div>
          </div>
        </div>
      </section>

      {/* 8. Final Call to Action */}
      <section className="lp-cta-section">
        <div className="lp-container lp-cta-box">
          <h2>Ready to Make Your Documents Easier to Understand?</h2>
          <p>Create your free CognitChat account and start chatting with your PDFs in seconds.</p>
          <button type="button" className="lp-btn-primary lp-btn-lg" onClick={() => onNavigate('register')}>
            Get Started with CognitChat <ArrowRight size={18} />
          </button>
        </div>
      </section>

      {/* 8. Footer */}
      <footer className="lp-footer">
        <div className="lp-container lp-footer-grid">
          <div>
            <div className="lp-brand">
              <CognitChatLogo size={30} />
              <span className="lp-brand-text">Cognit<span>Chat</span></span>
            </div>
            <p className="lp-footer-desc">
              Ask Anything. Understand Everything. Powered by Cognitbotz.
            </p>
          </div>
          <div className="lp-footer-links">
            <h4>Navigation</h4>
            <a href="#home" onClick={(e) => { e.preventDefault(); scrollTo('home'); }}>Home</a>
            <a href="#features" onClick={(e) => { e.preventDefault(); scrollTo('features'); }}>Features</a>
            <a href="#how-it-works" onClick={(e) => { e.preventDefault(); scrollTo('how-it-works'); }}>How It Works</a>
            <a href="#about" onClick={(e) => { e.preventDefault(); scrollTo('about'); }}>About</a>
          </div>
          <div className="lp-footer-links">
            <h4>Legal</h4>
            <a href="#about" onClick={(e) => { e.preventDefault(); scrollTo('about'); }}>Privacy Policy</a>
            <a href="#about" onClick={(e) => { e.preventDefault(); scrollTo('about'); }}>Terms and Conditions</a>
          </div>
        </div>
        <div className="lp-container lp-footer-bottom">
          <span>&copy; {new Date().getFullYear()} CognitChat · Powered by Cognitbotz. All rights reserved.</span>
        </div>
      </footer>
    </div>
  );
}
