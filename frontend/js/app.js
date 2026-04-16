/**
 * AI-Driven RCA Engine — Main Application Controller v2.0
 * Handles UI state, analysis workflow, result rendering,
 * 3D interactions, particle systems, and micro-animations.
 */

document.addEventListener('DOMContentLoaded', () => {
  const app = new RCAApp();
  app.init();
});


class RCAApp {
  constructor() {
    this.currentTab = 'logs';
    this.isAnalyzing = false;
    this.demoScenarios = [];
    this.lastResult = null;
    this.analysisCount = 0;
    this.mouseX = 0;
    this.mouseY = 0;
  }

  async init() {
    this.bindTabs();
    this.bindActions();
    this.initParticleNetwork();
    this.initMouseSpotlight();
    this.initTiltEffects();
    this.initRippleEffects();
    this.initTypingSubtitle();
    this.initCountUpAnimations();
    this.createFloatingParticles();
    await this.loadDemoScenarios();
    await this.checkHealth();
  }

  // ══════════════════════════════════════════════════════════
  // TAB SWITCHING
  // ══════════════════════════════════════════════════════════

  bindTabs() {
    document.querySelectorAll('.tab-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const tab = btn.dataset.tab;
        this.switchTab(tab);
      });
    });
  }

  switchTab(tab) {
    this.currentTab = tab;
    document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    document.querySelector(`[data-tab="${tab}"]`)?.classList.add('active');
    document.getElementById(`tab-${tab}`)?.classList.add('active');
  }

  // ══════════════════════════════════════════════════════════
  // ACTIONS
  // ══════════════════════════════════════════════════════════

  bindActions() {
    document.getElementById('btn-analyze')?.addEventListener('click', (e) => {
      this.createRipple(e);
      this.runAnalysis();
    });
    document.getElementById('btn-clear')?.addEventListener('click', (e) => {
      this.createRipple(e);
      this.clearAll();
    });
  }

  // ══════════════════════════════════════════════════════════
  // INTERACTIVE PARTICLE NETWORK (Canvas)
  // ══════════════════════════════════════════════════════════

  initParticleNetwork() {
    const canvas = document.getElementById('particle-canvas');
    if (!canvas) return;

    const ctx = canvas.getContext('2d');
    let particles = [];
    const PARTICLE_COUNT = 60;
    const CONNECTION_DISTANCE = 150;
    const MOUSE_RADIUS = 200;
    let animationId;

    const resize = () => {
      canvas.width = window.innerWidth;
      canvas.height = window.innerHeight;
    };

    resize();
    window.addEventListener('resize', resize);

    // Track mouse for interactive connections
    document.addEventListener('mousemove', (e) => {
      this.mouseX = e.clientX;
      this.mouseY = e.clientY;
    });

    class Particle {
      constructor() {
        this.x = Math.random() * canvas.width;
        this.y = Math.random() * canvas.height;
        this.vx = (Math.random() - 0.5) * 0.5;
        this.vy = (Math.random() - 0.5) * 0.5;
        this.radius = Math.random() * 2 + 0.5;
        this.hue = Math.random() > 0.5 ? 170 : 260; // cyan or violet
        this.alpha = Math.random() * 0.3 + 0.1;
      }

      update() {
        this.x += this.vx;
        this.y += this.vy;

        // Bounce off edges
        if (this.x < 0 || this.x > canvas.width) this.vx *= -1;
        if (this.y < 0 || this.y > canvas.height) this.vy *= -1;

        // Subtle mouse attraction
        const dx = this.x - app.mouseX;
        const dy = this.y - app.mouseY;
        const dist = Math.sqrt(dx * dx + dy * dy);
        if (dist < MOUSE_RADIUS && dist > 0) {
          const force = (MOUSE_RADIUS - dist) / MOUSE_RADIUS * 0.01;
          this.vx -= (dx / dist) * force;
          this.vy -= (dy / dist) * force;
        }

        // Damping
        this.vx *= 0.999;
        this.vy *= 0.999;
      }

      draw() {
        ctx.beginPath();
        ctx.arc(this.x, this.y, this.radius, 0, Math.PI * 2);
        ctx.fillStyle = `hsla(${this.hue}, 100%, 70%, ${this.alpha})`;
        ctx.fill();
      }
    }

    // Initialize particles
    for (let i = 0; i < PARTICLE_COUNT; i++) {
      particles.push(new Particle());
    }

    const app = this;

    const animate = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);

      // Update and draw particles
      particles.forEach(p => {
        p.update();
        p.draw();
      });

      // Draw connections between nearby particles
      for (let i = 0; i < particles.length; i++) {
        for (let j = i + 1; j < particles.length; j++) {
          const dx = particles[i].x - particles[j].x;
          const dy = particles[i].y - particles[j].y;
          const dist = Math.sqrt(dx * dx + dy * dy);

          if (dist < CONNECTION_DISTANCE) {
            const opacity = (1 - dist / CONNECTION_DISTANCE) * 0.08;
            ctx.beginPath();
            ctx.moveTo(particles[i].x, particles[i].y);
            ctx.lineTo(particles[j].x, particles[j].y);
            ctx.strokeStyle = `rgba(0, 245, 212, ${opacity})`;
            ctx.lineWidth = 0.5;
            ctx.stroke();
          }
        }

        // Draw connections to mouse
        const mdx = particles[i].x - app.mouseX;
        const mdy = particles[i].y - app.mouseY;
        const mdist = Math.sqrt(mdx * mdx + mdy * mdy);

        if (mdist < MOUSE_RADIUS) {
          const opacity = (1 - mdist / MOUSE_RADIUS) * 0.15;
          ctx.beginPath();
          ctx.moveTo(particles[i].x, particles[i].y);
          ctx.lineTo(app.mouseX, app.mouseY);
          ctx.strokeStyle = `rgba(123, 47, 247, ${opacity})`;
          ctx.lineWidth = 0.8;
          ctx.stroke();
        }
      }

      animationId = requestAnimationFrame(animate);
    };

    animate();
  }

  // ══════════════════════════════════════════════════════════
  // MOUSE-TRACKING SPOTLIGHT
  // ══════════════════════════════════════════════════════════

  initMouseSpotlight() {
    const spotlight = document.getElementById('spotlight');
    if (!spotlight) return;

    let isActive = false;

    document.addEventListener('mousemove', (e) => {
      if (!isActive) {
        spotlight.classList.add('active');
        isActive = true;
      }
      spotlight.style.left = e.clientX + 'px';
      spotlight.style.top = e.clientY + 'px';
    });

    document.addEventListener('mouseleave', () => {
      spotlight.classList.remove('active');
      isActive = false;
    });
  }

  // ══════════════════════════════════════════════════════════
  // 3D TILT EFFECTS ON CARDS
  // ══════════════════════════════════════════════════════════

  initTiltEffects() {
    document.querySelectorAll('[data-tilt]').forEach(el => {
      const maxTilt = parseFloat(el.dataset.tiltMax) || 5;

      el.addEventListener('mousemove', (e) => {
        const rect = el.getBoundingClientRect();
        const centerX = rect.left + rect.width / 2;
        const centerY = rect.top + rect.height / 2;
        const x = (e.clientX - centerX) / (rect.width / 2);
        const y = (e.clientY - centerY) / (rect.height / 2);

        el.style.transform = `
          perspective(1000px)
          rotateX(${-y * maxTilt}deg)
          rotateY(${x * maxTilt}deg)
          translateZ(5px)
        `;
      });

      el.addEventListener('mouseleave', () => {
        el.style.transform = '';
        el.style.transition = 'transform 0.5s cubic-bezier(0.16, 1, 0.3, 1)';
        setTimeout(() => {
          el.style.transition = '';
        }, 500);
      });
    });
  }

  // ══════════════════════════════════════════════════════════
  // RIPPLE EFFECT ON BUTTONS
  // ══════════════════════════════════════════════════════════

  initRippleEffects() {
    document.querySelectorAll('.btn').forEach(btn => {
      btn.addEventListener('click', (e) => this.createRipple(e));
    });
  }

  createRipple(e) {
    const btn = e.currentTarget;
    const rect = btn.getBoundingClientRect();
    const size = Math.max(rect.width, rect.height);
    const x = e.clientX - rect.left - size / 2;
    const y = e.clientY - rect.top - size / 2;

    const ripple = document.createElement('span');
    ripple.className = 'ripple';
    ripple.style.cssText = `
      width: ${size}px;
      height: ${size}px;
      left: ${x}px;
      top: ${y}px;
    `;

    btn.appendChild(ripple);
    setTimeout(() => ripple.remove(), 600);
  }

  // ══════════════════════════════════════════════════════════
  // TYPING SUBTITLE ANIMATION
  // ══════════════════════════════════════════════════════════

  initTypingSubtitle() {
    const el = document.getElementById('typing-subtitle');
    if (!el) return;

    const phrases = [
      'Root Cause Analysis · DevOps Intelligence',
      'AI-Powered Incident Resolution',
      'Intelligent SRE Troubleshooting',
      '8-Stage Analysis Pipeline',
      'Log Parsing · Metrics Correlation',
      'Hypothesis Generation Engine',
    ];

    let phraseIndex = 0;
    let charIndex = 0;
    let isDeleting = false;
    let typingTimeout;

    const type = () => {
      const currentPhrase = phrases[phraseIndex];

      if (isDeleting) {
        el.textContent = currentPhrase.substring(0, charIndex - 1);
        charIndex--;
      } else {
        el.textContent = currentPhrase.substring(0, charIndex + 1);
        charIndex++;
      }

      let speed = isDeleting ? 30 : 60;

      if (!isDeleting && charIndex === currentPhrase.length) {
        speed = 2500; // Pause at end
        isDeleting = true;
      } else if (isDeleting && charIndex === 0) {
        isDeleting = false;
        phraseIndex = (phraseIndex + 1) % phrases.length;
        speed = 500; // Pause before next phrase
      }

      typingTimeout = setTimeout(type, speed);
    };

    type();
  }

  // ══════════════════════════════════════════════════════════
  // COUNT-UP ANIMATIONS FOR STATS
  // ══════════════════════════════════════════════════════════

  initCountUpAnimations() {
    // Animate the analysis count
    this.animateValue('stat-analyses', 0, 1247, 2000);
  }

  animateValue(id, start, end, duration) {
    const el = document.getElementById(id);
    if (!el) return;

    const startTime = performance.now();
    const update = (currentTime) => {
      const elapsed = currentTime - startTime;
      const progress = Math.min(elapsed / duration, 1);
      // Ease-out cubic
      const eased = 1 - Math.pow(1 - progress, 3);
      const value = Math.floor(start + (end - start) * eased);
      el.textContent = value.toLocaleString();
      if (progress < 1) {
        requestAnimationFrame(update);
      }
    };
    requestAnimationFrame(update);
  }

  // ══════════════════════════════════════════════════════════
  // DEMO SCENARIOS
  // ══════════════════════════════════════════════════════════

  async loadDemoScenarios() {
    try {
      this.demoScenarios = await api.getDemoScenarios();
      this.renderDemoBar();
    } catch (e) {
      console.warn('Could not load demo scenarios:', e);
    }
  }

  renderDemoBar() {
    const bar = document.getElementById('demo-bar');
    if (!bar || !this.demoScenarios.length) return;

    const buttons = this.demoScenarios.map((s, i) => 
      `<button class="demo-btn" data-index="${i}">${s.title}</button>`
    ).join('');
    
    bar.innerHTML = `<span class="demo-bar-label">⚡ Quick Demo:</span>${buttons}`;
    
    bar.querySelectorAll('.demo-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        const scenario = this.demoScenarios[parseInt(btn.dataset.index)];
        this.loadScenario(scenario);
      });
    });
  }

  loadScenario(scenario) {
    document.getElementById('input-logs').value = scenario.logs || '';
    document.getElementById('input-metrics').value = scenario.metrics || '';
    document.getElementById('input-errors').value = scenario.errors || '';
    document.getElementById('input-context').value = scenario.system_context || '';
    
    // 3D flash effect on textareas
    document.querySelectorAll('textarea.input-area').forEach((ta, i) => {
      setTimeout(() => {
        ta.style.borderColor = 'var(--accent-violet)';
        ta.style.boxShadow = '0 0 20px rgba(123, 47, 247, 0.2)';
        ta.style.transform = 'scale(1.01)';
        setTimeout(() => {
          ta.style.borderColor = '';
          ta.style.boxShadow = '';
          ta.style.transform = '';
        }, 400);
      }, i * 100);
    });
    
    this.switchTab('logs');
  }

  // ══════════════════════════════════════════════════════════
  // ANALYSIS
  // ══════════════════════════════════════════════════════════

  async runAnalysis() {
    if (this.isAnalyzing) return;

    const data = {
      logs: document.getElementById('input-logs')?.value || '',
      metrics: document.getElementById('input-metrics')?.value || '',
      errors: document.getElementById('input-errors')?.value || '',
      system_context: document.getElementById('input-context')?.value || '',
      include_past_incidents: true,
    };

    if (!data.logs.trim() && !data.metrics.trim() && !data.errors.trim()) {
      this.showToast('Please provide at least one input (logs, metrics, or errors)', 'warning');
      // Shake the input panel
      const inputPanel = document.querySelector('.input-panel');
      inputPanel.style.animation = 'shake 0.5s ease-in-out';
      setTimeout(() => inputPanel.style.animation = '', 500);
      return;
    }

    this.isAnalyzing = true;
    const btn = document.getElementById('btn-analyze');
    btn.classList.add('loading');
    btn.disabled = true;

    // Show 3D progress
    this.showProgress();

    try {
      const result = await api.analyze(data);
      this.lastResult = result;
      this.analysisCount++;
      document.getElementById('stat-analyses').textContent = 
        (1247 + this.analysisCount).toLocaleString();
      this.renderResults(result);
      this.showToast('Analysis complete! Root cause identified.', 'success');
    } catch (e) {
      this.showToast(`Analysis failed: ${e.message}`, 'error');
      this.showPlaceholder();
    } finally {
      this.isAnalyzing = false;
      btn.classList.remove('loading');
      btn.disabled = false;
    }
  }

  // ══════════════════════════════════════════════════════════
  // PROGRESS DISPLAY — with 3D Loading Cube
  // ══════════════════════════════════════════════════════════

  showProgress() {
    const stages = [
      'System Understanding',
      'Signal Extraction — Logs',
      'Signal Extraction — Metrics',
      'Severity Classification',
      'Incident Matching',
      'Hypothesis Generation',
      'Root Cause Identification',
      'Remediation & Validation',
    ];

    const resultsArea = document.getElementById('results-area');
    resultsArea.innerHTML = `
      <div class="card-header">
        <h2><span class="icon">⚙️</span> Analyzing...</h2>
      </div>
      <div class="analysis-progress" id="progress-container">
        <div class="loading-cube-container">
          <div class="loading-cube">
            <div class="loading-cube-inner">
              <div class="loading-cube-face"></div>
              <div class="loading-cube-face"></div>
              <div class="loading-cube-face"></div>
              <div class="loading-cube-face"></div>
              <div class="loading-cube-face"></div>
              <div class="loading-cube-face"></div>
            </div>
          </div>
          <div class="loading-text">Processing analysis pipeline...</div>
        </div>
        ${stages.map((s, i) => `
          <div class="progress-stage" id="stage-${i}">
            <div class="stage-indicator">
              <span class="stage-icon"></span>
            </div>
            <div class="stage-info">
              <div class="stage-name">${s}</div>
              <div class="stage-detail">Waiting...</div>
            </div>
          </div>
        `).join('')}
      </div>
    `;

    // Animate stages with staggered timing
    stages.forEach((_, i) => {
      setTimeout(() => {
        const stage = document.getElementById(`stage-${i}`);
        if (!stage) return;
        
        // Mark previous as complete
        if (i > 0) {
          const prev = document.getElementById(`stage-${i-1}`);
          prev?.classList.remove('active');
          prev?.classList.add('complete');
          const prevIcon = prev?.querySelector('.stage-icon');
          if (prevIcon) prevIcon.textContent = '✓';
          const prevDetail = prev?.querySelector('.stage-detail');
          if (prevDetail) prevDetail.textContent = 'Complete';
        }
        
        stage.classList.add('active');
        const detail = stage.querySelector('.stage-detail');
        if (detail) detail.textContent = 'Processing...';
      }, i * 400);
    });

    // Mark last stage complete
    setTimeout(() => {
      const last = document.getElementById(`stage-${stages.length - 1}`);
      last?.classList.remove('active');
      last?.classList.add('complete');
      const lastIcon = last?.querySelector('.stage-icon');
      if (lastIcon) lastIcon.textContent = '✓';
      const lastDetail = last?.querySelector('.stage-detail');
      if (lastDetail) lastDetail.textContent = 'Complete';

      // Hide loading cube
      const loadingCube = document.querySelector('.loading-cube-container');
      if (loadingCube) {
        loadingCube.style.opacity = '0';
        loadingCube.style.transform = 'scale(0.5)';
        loadingCube.style.transition = 'all 0.4s ease-out';
      }
    }, stages.length * 400);
  }

  // ══════════════════════════════════════════════════════════
  // RENDER RESULTS — with animations
  // ══════════════════════════════════════════════════════════

  renderResults(result) {
    const resultsArea = document.getElementById('results-area');
    
    const severityClass = (result.severity || 'SEV3').toLowerCase();
    
    resultsArea.innerHTML = `
      <div class="card-header">
        <h2><span class="icon">🔍</span> Analysis Results</h2>
        <span class="severity-badge ${severityClass}">${result.severity || 'SEV3'}</span>
      </div>
      <div class="card-body">
        
        <!-- System Summary -->
        <div class="result-section">
          <div class="section-title"><span class="icon">📋</span> System Summary</div>
          <div class="summary-text">${this.escapeHtml(result.system_summary || 'No summary available')}</div>
        </div>

        <!-- Key Anomalies -->
        ${result.key_anomalies?.length ? `
        <div class="result-section">
          <div class="section-title"><span class="icon">⚠️</span> Key Anomalies</div>
          <div class="anomaly-tags">
            ${result.key_anomalies.map(a => `<span class="anomaly-tag">${this.escapeHtml(a)}</span>`).join('')}
          </div>
        </div>
        ` : ''}

        <!-- Hypotheses -->
        <div class="result-section">
          <div class="section-title"><span class="icon">🧠</span> Hypotheses</div>
          ${(result.hypotheses || []).map((h, i) => this.renderHypothesis(h, i === 0)).join('')}
        </div>

        <!-- Root Cause -->
        <div class="result-section">
          <div class="section-title"><span class="icon">🎯</span> Root Cause</div>
          <div class="root-cause-box">
            <div class="root-cause-text">${this.escapeHtml(result.final_root_cause || 'Unable to determine')}</div>
          </div>
        </div>

        <!-- Causal Chain -->
        ${result.causal_chain?.length ? `
        <div class="result-section">
          <div class="section-title"><span class="icon">🔗</span> Causal Chain</div>
          <div class="causal-chain">
            ${result.causal_chain.map((step, i) => `
              <div class="chain-step">
                <div class="chain-number">${i + 1}</div>
                <div class="chain-text">${this.escapeHtml(step)}</div>
              </div>
            `).join('')}
          </div>
        </div>
        ` : ''}

        <!-- Recommended Fixes -->
        ${result.recommended_fixes ? this.renderFixes(result.recommended_fixes) : ''}

        <!-- Similar Past Incidents -->
        ${result.similar_incidents?.length ? `
        <div class="result-section">
          <div class="section-title"><span class="icon">📚</span> Similar Past Incidents</div>
          ${result.similar_incidents.map(inc => `
            <div class="incident-card">
              <div class="incident-title">${this.escapeHtml(inc.title || '')}</div>
              <div class="incident-similarity">Similarity: ${Math.round((inc.similarity_score || 0) * 100)}%</div>
              <div class="incident-detail"><strong>Root Cause:</strong> ${this.escapeHtml(inc.root_cause || '')}</div>
              <div class="incident-detail"><strong>Fix:</strong> ${this.escapeHtml(inc.fix_applied || '')}</div>
            </div>
          `).join('')}
        </div>
        ` : ''}

        <!-- Validation Steps -->
        ${result.validation_steps?.length ? `
        <div class="result-section">
          <div class="section-title"><span class="icon">✅</span> Validation Steps</div>
          <ol class="validation-list">
            ${result.validation_steps.map(step => `<li>${this.escapeHtml(step)}</li>`).join('')}
          </ol>
        </div>
        ` : ''}

        <!-- Analysis Stages -->
        ${result.analysis_stages?.length ? `
        <div class="result-section">
          <div class="section-title"><span class="icon">⚙️</span> Analysis Pipeline</div>
          <div class="stages-summary">
            ${result.analysis_stages.map(s => `
              <div class="stage-chip complete">
                <span class="check">✓</span>
                <span>${this.escapeHtml(s.stage || '')}</span>
              </div>
            `).join('')}
          </div>
        </div>
        ` : ''}

        <!-- Raw JSON -->
        <details class="json-toggle">
          <summary>📄 View Raw JSON Output</summary>
          <pre class="json-output">${this.escapeHtml(JSON.stringify(result, null, 2))}</pre>
        </details>

      </div>
    `;

    // Re-init tilt on new result cards
    this.initResultInteractions();
  }

  renderHypothesis(h, isTop) {
    const confidence = h.confidence || 0;
    const level = confidence >= 70 ? 'high' : confidence >= 40 ? 'medium' : 'low';
    
    return `
      <div class="hypothesis-card ${isTop ? 'top-pick' : ''}">
        <div class="hypothesis-header">
          <div class="hypothesis-cause">${isTop ? '★ ' : ''}${this.escapeHtml(h.cause || '')}</div>
          <div class="confidence-gauge">
            <div class="confidence-bar">
              <div class="confidence-fill ${level}" style="width: ${confidence}%"></div>
            </div>
            <span class="confidence-label">${confidence}%</span>
          </div>
        </div>
        ${h.evidence?.length ? `
          <ul class="hypothesis-evidence">
            ${h.evidence.map(e => `<li>${this.escapeHtml(e)}</li>`).join('')}
          </ul>
        ` : ''}
      </div>
    `;
  }

  renderFixes(fixes) {
    const sections = [];
    if (fixes.immediate?.length) {
      sections.push(`
        <div class="fix-category">
          <div class="fix-label immediate">🚨 Immediate Fixes</div>
          <ul class="fix-list">${fixes.immediate.map(f => `<li>${this.escapeHtml(f)}</li>`).join('')}</ul>
        </div>
      `);
    }
    if (fixes.long_term?.length) {
      sections.push(`
        <div class="fix-category">
          <div class="fix-label long-term">🔧 Long-Term Fixes</div>
          <ul class="fix-list">${fixes.long_term.map(f => `<li>${this.escapeHtml(f)}</li>`).join('')}</ul>
        </div>
      `);
    }
    if (fixes.preventive?.length) {
      sections.push(`
        <div class="fix-category">
          <div class="fix-label preventive">🛡️ Preventive Measures</div>
          <ul class="fix-list">${fixes.preventive.map(f => `<li>${this.escapeHtml(f)}</li>`).join('')}</ul>
        </div>
      `);
    }
    if (!sections.length) return '';
    return `
      <div class="result-section">
        <div class="section-title"><span class="icon">💊</span> Recommended Fixes</div>
        ${sections.join('')}
      </div>
    `;
  }

  // ══════════════════════════════════════════════════════════
  // RESULT INTERACTIONS (post-render)
  // ══════════════════════════════════════════════════════════

  initResultInteractions() {
    // Add hover 3D effect to hypothesis cards
    document.querySelectorAll('.hypothesis-card').forEach(card => {
      card.addEventListener('mousemove', (e) => {
        const rect = card.getBoundingClientRect();
        const x = (e.clientX - rect.left) / rect.width;
        const y = (e.clientY - rect.top) / rect.height;
        card.style.transform = `
          perspective(600px)
          rotateX(${(y - 0.5) * -4}deg)
          rotateY(${(x - 0.5) * 4}deg)
          translateZ(5px)
        `;
      });

      card.addEventListener('mouseleave', () => {
        card.style.transform = '';
      });
    });

    // Add intersection observer for scroll-reveal animations
    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.style.animationPlayState = 'running';
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.1 });

    document.querySelectorAll('.result-section').forEach(section => {
      observer.observe(section);
    });
  }

  // ══════════════════════════════════════════════════════════
  // CLEAR
  // ══════════════════════════════════════════════════════════

  clearAll() {
    document.querySelectorAll('textarea.input-area').forEach((ta, i) => {
      setTimeout(() => {
        ta.value = '';
        ta.style.transform = 'scale(0.98)';
        setTimeout(() => ta.style.transform = '', 200);
      }, i * 80);
    });
    this.showPlaceholder();
    this.lastResult = null;
  }

  showPlaceholder() {
    const resultsArea = document.getElementById('results-area');
    resultsArea.innerHTML = `
      <div class="card-header">
        <h2><span class="icon">🔍</span> Analysis Results</h2>
      </div>
      <div class="results-placeholder">
        <div class="placeholder-3d">
          <div class="orbit-ring ring-1">
            <div class="orbit-dot"></div>
          </div>
          <div class="orbit-ring ring-2">
            <div class="orbit-dot"></div>
          </div>
          <div class="orbit-ring ring-3">
            <div class="orbit-dot"></div>
          </div>
          <div class="placeholder-icon-center">🛰️</div>
        </div>
        <p>Paste your logs, metrics, or errors and click <strong>Analyze</strong> to start root cause analysis</p>
        <p style="font-size: 0.75rem; color: var(--text-muted);">Or try a quick demo scenario above ↑</p>
      </div>
    `;
  }

  // ══════════════════════════════════════════════════════════
  // TOAST NOTIFICATIONS — Enhanced with 3D
  // ══════════════════════════════════════════════════════════

  showToast(message, type = 'info') {
    const existing = document.querySelector('.toast');
    if (existing) existing.remove();

    const icons = {
      success: '✅',
      error: '❌',
      warning: '⚠️',
      info: 'ℹ️',
    };

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `<span>${icons[type] || icons.info}</span> ${message}`;
    document.body.appendChild(toast);

    setTimeout(() => {
      toast.style.animation = 'toastSlideOut 0.4s var(--ease-out) forwards';
      setTimeout(() => toast.remove(), 400);
    }, 3500);
  }

  // ══════════════════════════════════════════════════════════
  // FLOATING PARTICLES (background)
  // ══════════════════════════════════════════════════════════

  createFloatingParticles() {
    const container = document.body;
    for (let i = 0; i < 10; i++) {
      const particle = document.createElement('div');
      particle.className = 'particle';
      particle.style.left = `${Math.random() * 100}%`;
      particle.style.animationDelay = `${Math.random() * 15}s`;
      particle.style.animationDuration = `${15 + Math.random() * 10}s`;
      if (Math.random() > 0.5) {
        particle.style.background = 'var(--accent-violet)';
      }
      container.appendChild(particle);
    }
  }

  // ══════════════════════════════════════════════════════════
  // HEALTH CHECK
  // ══════════════════════════════════════════════════════════

  async checkHealth() {
    const badge = document.getElementById('status-badge');
    const isHealthy = await api.healthCheck();
    if (badge) {
      if (isHealthy) {
        badge.innerHTML = '<span class="status-dot"></span> Engine Online';
        badge.style.borderColor = 'rgba(16, 185, 129, 0.3)';
      } else {
        badge.innerHTML = '<span class="status-dot" style="background: var(--accent-rose)"></span> Offline';
        badge.style.background = 'var(--accent-rose-dim)';
        badge.style.borderColor = 'rgba(244, 63, 94, 0.3)';
        badge.style.color = 'var(--accent-rose)';
      }
    }
  }

  // ══════════════════════════════════════════════════════════
  // UTILITIES
  // ══════════════════════════════════════════════════════════

  escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = String(text);
    return div.innerHTML;
  }
}

// ══════════════════════════════════════════════════════════
// EXTRA KEYFRAMES (injected via JS)
// ══════════════════════════════════════════════════════════

const style = document.createElement('style');
style.textContent = `
  @keyframes shake {
    0%, 100% { transform: translateX(0); }
    10%, 30%, 50%, 70%, 90% { transform: translateX(-4px); }
    20%, 40%, 60%, 80% { transform: translateX(4px); }
  }
`;
document.head.appendChild(style);
