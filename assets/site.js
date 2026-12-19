(() => {
  const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const bar = document.querySelector('[data-site-bar]');
  const toggle = document.querySelector('[data-menu-toggle]');
  const nav = document.querySelector('[data-site-nav]');
  const hero = document.querySelector('[data-hero]');
  const pageDots = document.querySelector('#page-dots');

  if (pageDots && !reduce) {
    document.documentElement.classList.add('has-page-snap');
  }

  let siteConfig = {
    formEndpoint: 'https://formsubmit.co/ajax/vchsphotography@gmail.com',
    inquiryEmail: 'vchsphotography@gmail.com',
    instagramHandle: '@vchs_photography',
  };

  const configUrl = document.querySelector('script[src*="site.js"]')?.src.includes('../')
    ? '../data/site.json'
    : 'data/site.json';

  fetch(configUrl)
    .then((r) => (r.ok ? r.json() : null))
    .then((data) => {
      if (!data) return;
      siteConfig = {
        formEndpoint: (data.formEndpoint || '').trim(),
        inquiryEmail: (data.inquiryEmail || '').trim(),
        instagramHandle: data.instagramHandle || '@vchs_photography',
      };
      document.querySelectorAll('[data-inquiry-form]').forEach((form) => {
        if (!form.dataset.endpoint && siteConfig.formEndpoint) {
          form.dataset.endpoint = siteConfig.formEndpoint;
        }
      });
    })
    .catch(() => {});

  if (toggle && nav) {
    const close = () => {
      nav.classList.remove('open');
      toggle.setAttribute('aria-expanded', 'false');
      toggle.textContent = 'Menu';
    };
    toggle.addEventListener('click', () => {
      const open = !nav.classList.contains('open');
      nav.classList.toggle('open', open);
      toggle.setAttribute('aria-expanded', String(open));
      toggle.textContent = open ? 'Close' : 'Menu';
    });
    nav.querySelectorAll('a').forEach((link) => link.addEventListener('click', close));
    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape') close();
    });
  }

  if (bar && hero) {
    bar.classList.add('is-over-hero');
    const observer = new IntersectionObserver(
      ([entry]) => {
        const onHero = entry.isIntersecting;
        bar.classList.toggle('is-over-hero', onHero);
        if (pageDots) pageDots.classList.toggle('is-ink', !onHero);
      },
      { threshold: 0.12 }
    );
    observer.observe(hero);
  }

  if (pageDots) {
    const pageLinks = [...pageDots.querySelectorAll('a')];
    const sections = [...document.querySelectorAll('#home, main > .page-section')];
    const markPage = (id) => {
      pageLinks.forEach((link) => {
        if (link.getAttribute('href') === `#${id}`) link.setAttribute('aria-current', 'true');
        else link.removeAttribute('aria-current');
      });
    };
    const sectionObserver = new IntersectionObserver(
      (entries) => {
        const visible = entries
          .filter((entry) => entry.isIntersecting)
          .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
        if (!visible) return;
        markPage(visible.target.id);
      },
      { threshold: [0.35, 0.62] }
    );
    sections.forEach((section) => sectionObserver.observe(section));
  }

  if (!reduce) {
    const media = hero?.querySelector('.hero-media');
    if (media) {
      media.classList.add('is-alive');
      const slides = [...media.querySelectorAll('img')];
      slides.forEach((img) => {
        if (img.dataset.src) img.src = img.dataset.src;
      });
      if (slides.length > 1) {
        let at = 0;
        setInterval(() => {
          if (document.hidden) return;
          const next = slides[(at + 1) % slides.length];
          if (!next.complete || !next.naturalWidth) return;
          slides[at].classList.remove('is-active');
          at = (at + 1) % slides.length;
          next.classList.add('is-active');
        }, 6500);
      }
    }

    const heroCopy = document.querySelector('[data-hero-copy]');
    if (heroCopy) {
      requestAnimationFrame(() => heroCopy.classList.add('is-ready'));
    }

    const reveals = [...document.querySelectorAll('.reveal')];
    if (reveals.length) {
      const io = new IntersectionObserver(
        (entries) => {
          entries.forEach((entry) => {
            if (!entry.isIntersecting) return;
            entry.target.classList.add('is-in');
            io.unobserve(entry.target);
          });
        },
        { threshold: 0.14, rootMargin: '0px 0px -8% 0px' }
      );
      reveals.forEach((node, i) => {
        node.style.setProperty('--reveal-delay', `${Math.min(i % 6, 5) * 70}ms`);
        io.observe(node);
      });
      // Anchor jumps can skip past sections without an intersection event;
      // reveal anything already above the fold so nothing stays invisible.
      let sweepQueued = false;
      const sweep = () => {
        sweepQueued = false;
        reveals.forEach((node) => {
          if (!node.classList.contains('is-in') && node.getBoundingClientRect().top < window.innerHeight) {
            node.classList.add('is-in');
            io.unobserve(node);
          }
        });
      };
      window.addEventListener('scroll', () => {
        if (!sweepQueued) { sweepQueued = true; requestAnimationFrame(sweep); }
      }, { passive: true });
      window.addEventListener('load', sweep);
    }

    window.addEventListener('load', () => {
      document.querySelectorAll('img:not(.is-loaded)').forEach((img) => img.classList.add('is-loaded'));
    });
    document.querySelectorAll('img').forEach((img) => {
      const mark = () => img.classList.add('is-loaded');
      if (img.complete && img.naturalWidth) mark();
      else img.addEventListener('load', mark, { once: true });
    });
  } else {
    document.querySelectorAll('.reveal').forEach((node) => node.classList.add('is-in'));
    document.querySelectorAll('[data-hero-copy]').forEach((node) => node.classList.add('is-ready'));
    document.querySelectorAll('img').forEach((img) => img.classList.add('is-loaded'));
  }

  document.querySelectorAll('[data-filter-group]').forEach((group) => {
    const buttons = [...group.querySelectorAll('[data-filter]')];
    const items = [...document.querySelectorAll(group.dataset.filterGroup)];
    buttons.forEach((button) => {
      button.addEventListener('click', () => {
        const value = button.dataset.filter;
        buttons.forEach((other) => {
          const on = other === button;
          other.classList.toggle('is-active', on);
          other.setAttribute('aria-pressed', String(on));
        });
        items.forEach((item) => {
          const cats = (item.dataset.categories || item.dataset.category || '')
            .split('|')
            .map((part) => part.trim())
            .filter(Boolean);
          const show = value === 'all' || cats.includes(value) || item.dataset.album === value;
          item.hidden = !show;
          item.style.display = show ? '' : 'none';
        });
        document.dispatchEvent(new CustomEvent('vchs:filters'));
      });
    });
    const preset = buttons.find((button) => button.hasAttribute('data-default'));
    if (preset) preset.click();
  });


  function payloadLines(payload) {
    return Object.entries(payload)
      .filter(([, v]) => String(v || '').trim())
      .map(([k, v]) => `${k}: ${v}`)
      .join('\n');
  }

  function copyText(text) {
    if (navigator.clipboard?.writeText) return navigator.clipboard.writeText(text);
    const area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.left = '-9999px';
    document.body.appendChild(area);
    area.select();
    document.execCommand('copy');
    area.remove();
    return Promise.resolve();
  }

  const bookForm = document.querySelector('[data-book-form]');
  if (bookForm) {
    const select = bookForm.querySelector('[data-book-photographer]');
    const typeSelect = bookForm.querySelector('[data-book-type]');
    const serviceSelect = bookForm.querySelector('#service');
    const orgInput = bookForm.querySelector('#organization');
    const orgReq = bookForm.querySelector('[data-org-req]');
    const submitBtn = bookForm.querySelector('[data-book-submit]');
    const success = bookForm.querySelector('[data-form-success]');
    const query = new URLSearchParams(location.search);

    const clubEmail = () => (siteConfig.inquiryEmail || 'vchsphotography@gmail.com').trim();

    // Optional photographer preference: names only, no contact details.
    fetch('data/roster.json')
      .then((r) => (r.ok ? r.json() : []))
      .then((list) => {
        if (!select || !Array.isArray(list) || !list.length) return;
        const group = document.createElement('optgroup');
        group.label = 'Request a photographer';
        list.forEach((p) => group.appendChild(new Option(p.name, p.id)));
        select.appendChild(group);
        const pref = query.get('photographer') || '';
        if (pref && list.some((p) => p.id === pref)) select.value = pref;
      })
      .catch(() => {});

    // Preset from links like book.html?service=headshots or ?type=partnership
    const serviceKey = query.get('service');
    if (serviceKey && serviceSelect) {
      const opt = [...serviceSelect.options].find((o) => o.dataset.key === serviceKey);
      if (opt) serviceSelect.value = opt.value;
    }
    const typeKey = query.get('type');
    if (typeKey && typeSelect) {
      const map = { partnership: 'Community service partnership', organization: 'Organization', individual: 'Individual' };
      if (map[typeKey]) typeSelect.value = map[typeKey];
    }

    const syncOrgRequired = () => {
      const needsOrg = typeSelect && typeSelect.value && typeSelect.value !== 'Individual';
      if (orgInput) orgInput.required = Boolean(needsOrg);
      if (orgReq) orgReq.hidden = !needsOrg;
      if (!needsOrg && orgInput) setError(orgInput, '');
    };
    typeSelect?.addEventListener('change', syncOrgRequired);

    const today = () => {
      const now = new Date();
      return new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
    };
    bookForm.querySelectorAll('input[type="date"]').forEach((input) => { input.min = today(); });

    const fieldLabel = (field) =>
      (bookForm.querySelector(`label[for="${field.id}"]`)?.childNodes[0]?.textContent || field.name || 'This field').trim();

    function setError(field, message) {
      const wrap = field.closest('.field') || field.parentElement;
      let note = wrap.querySelector('.field-error');
      const base = (field.dataset.describedby ??= field.getAttribute('aria-describedby') || '');
      if (message) {
        if (!note) {
          note = document.createElement('p');
          note.className = 'field-error';
          note.id = `${field.id || field.name}-error`;
          wrap.appendChild(note);
        }
        note.textContent = message;
        field.setAttribute('aria-invalid', 'true');
        field.setAttribute('aria-describedby', `${base} ${note.id}`.trim());
      } else {
        note?.remove();
        field.removeAttribute('aria-invalid');
        if (base) field.setAttribute('aria-describedby', base);
        else field.removeAttribute('aria-describedby');
      }
    }

    const validate = (field) => {
      const value = String(field.value || '').trim();
      if (field.required && !value) return `${fieldLabel(field)} is required.`;
      if (field.type === 'email' && value && !/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(value)) {
        return 'Enter a valid email address, like name@example.com.';
      }
      if (field.type === 'number' && value) {
        const n = Number(value);
        if (!Number.isInteger(n) || n < 1) return 'Enter a whole number of people, 1 or more.';
      }
      if (field.type === 'date' && value && value < today()) return 'Choose a date that is today or later.';
      return '';
    };

    const fields = [...bookForm.querySelectorAll('input:not([name="company_website"]), select, textarea')];
    fields.forEach((field) => {
      field.addEventListener('blur', () => {
        if (field.getAttribute('aria-invalid') === 'true' || field.value) setError(field, validate(field));
      });
      field.addEventListener('input', () => {
        if (field.getAttribute('aria-invalid') === 'true') setError(field, validate(field));
      });
    });

    const panel = document.createElement('div');
    panel.className = 'form-state';
    panel.setAttribute('role', 'status');
    panel.setAttribute('aria-live', 'polite');
    panel.hidden = true;
    bookForm.after(panel);

    const showPanel = (kind, title, html) => {
      panel.className = `form-state form-state-${kind}`;
      panel.innerHTML = `<h3 tabindex="-1">${title}</h3>${html}`;
      panel.hidden = false;
      panel.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth', block: 'center' });
      panel.querySelector('h3').focus({ preventScroll: true });
    };

    const escapeHtml = (text) =>
      String(text).replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

    const setBusy = (busy) => {
      if (!submitBtn) return;
      submitBtn.disabled = busy;
      bookForm.setAttribute('aria-busy', String(busy));
      if (busy) {
        submitBtn.dataset.label = submitBtn.textContent;
        submitBtn.textContent = 'Sending…';
      } else if (submitBtn.dataset.label) {
        submitBtn.textContent = submitBtn.dataset.label;
      }
    };

    bookForm.addEventListener('submit', (event) => {
      event.preventDefault();
      const trap = bookForm.querySelector('[name="company_website"]');
      if (trap && trap.value.trim()) return;
      syncOrgRequired();

      let firstBad = null;
      fields.forEach((field) => {
        const message = validate(field);
        setError(field, message);
        if (message && !firstBad) firstBad = field;
      });
      if (firstBad) {
        if (success) {
          success.textContent = 'Please fix the highlighted fields.';
          success.classList.add('is-on', 'is-error');
        }
        firstBad.focus();
        return;
      }
      success?.classList.remove('is-on', 'is-error');
      panel.hidden = true;

      const data = Object.fromEntries(new FormData(bookForm).entries());
      const club = clubEmail();
      const who = select ? select.options[select.selectedIndex]?.text || 'No preference' : 'No preference';
      const service = data.service || 'Photography';
      const subjectLine = `${data.inquiry_type === 'Community service partnership' ? 'Partnership inquiry' : 'Booking request'}: ${service} — ${data.organization || data.name}`;

      // Human-readable labels become the rows of the email table.
      const rows = {
        Name: data.name,
        Email: data.email,
        Organization: data.organization || '—',
        'Inquiry type': data.inquiry_type,
        Service: service,
        'Photographer preference': who,
        'Estimated participants': data.participants || 'Not given',
        'Preferred date': data.preferred_date || 'Flexible',
        'Alternate date': data.alternate_date || '—',
        'Preferred time': data.preferred_time || 'Flexible',
        Location: data.location,
        'Intended usage': data.usage || 'Not given',
        'Community / nonprofit': data.nonprofit || 'No',
        Budget: data.budget || 'Requesting a quote',
        'Project description': data.description,
      };
      const summary = Object.entries(rows).map(([k, v]) => `${k}: ${v}`).join('\n');
      const mailHref = `mailto:${club}?subject=${encodeURIComponent(subjectLine)}&body=${encodeURIComponent(summary)}`;
      const endpoint = (siteConfig.formEndpoint || '').trim();

      const fallback = (reason) => {
        setBusy(false);
        showPanel(
          'error',
          'Your request was not sent',
          `<p>${escapeHtml(reason)} Your details are still in the form.</p>
           <p>You can email the same request to <strong>${escapeHtml(club)}</strong> instead. The button below opens your email app with everything filled in.</p>
           <div class="actions">
             <a class="btn btn-navy" href="${mailHref}">Email the request</a>
             <button type="button" class="btn btn-ghost" data-retry>Try again</button>
           </div>`
        );
        panel.querySelector('[data-retry]')?.addEventListener('click', () => {
          panel.hidden = true;
          bookForm.requestSubmit();
        });
      };

      if (!endpoint) {
        fallback('Online requests are unavailable right now.');
        return;
      }

      const body = {
        ...rows,
        _subject: subjectLine,
        _replyto: data.email,
        _template: 'table',
        _captcha: 'false',
      };

      setBusy(true);
      const controller = new AbortController();
      const timer = setTimeout(() => controller.abort(), 15000);
      fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify(body),
        signal: controller.signal,
      })
        .then((r) => r.json().catch(() => ({})).then((res) => ({ ok: r.ok, res })))
        .then(({ ok, res }) => {
          clearTimeout(timer);
          if (!ok || String(res.success) !== 'true') {
            fallback(
              /activat/i.test(res.message || '')
                ? 'Online requests are still being set up.'
                : 'The booking service did not accept the request.'
            );
            return;
          }
          setBusy(false);
          bookForm.reset();
          fields.forEach((field) => setError(field, ''));
          syncOrgRequired();
          bookForm.hidden = true;
          showPanel(
            'ok',
            'Request sent',
            `<p>Thank you, ${escapeHtml(data.name)}. Your ${escapeHtml(service.toLowerCase())} request reached the club inbox. An officer will reply to <strong>${escapeHtml(data.email)}</strong> within 2–3 school days.</p>
             <p class="form-note">This is not a confirmed booking until an officer replies.</p>
             <div class="actions"><button type="button" class="btn btn-ghost" data-again>Send another request</button></div>`
          );
          panel.querySelector('[data-again]')?.addEventListener('click', () => {
            panel.hidden = true;
            bookForm.hidden = false;
            bookForm.querySelector('input, select, textarea')?.focus();
          });
        })
        .catch(() => {
          clearTimeout(timer);
          fallback('The connection timed out or dropped.');
        });
    });
    syncOrgRequired();
  }

  document.querySelectorAll('[data-inquiry-form]').forEach((form) => {
    form.addEventListener('submit', (event) => {
      event.preventDefault();
      const trap = form.querySelector('[name="company_website"]');
      if (trap && trap.value.trim()) return;

      const required = [...form.querySelectorAll('[required]')];
      let ok = true;
      required.forEach((field) => {
        const valid =
          field.type === 'checkbox' || field.type === 'radio'
            ? field.checked
            : Boolean(String(field.value || '').trim());
        field.setAttribute('aria-invalid', String(!valid));
        if (!valid) ok = false;
      });
      if (!ok) return;

      const endpoint = (
        form.dataset.endpoint ||
        window.VCHS_FORM_ENDPOINT ||
        siteConfig.formEndpoint ||
        ''
      ).trim();
      const email = (siteConfig.inquiryEmail || '').trim();
      const success = form.querySelector('[data-form-success]');
      const payload = Object.fromEntries(new FormData(form).entries());
      delete payload.company_website;
      const summary = payloadLines(payload);
      const kind = form.dataset.formKind || 'inquiry';

      const show = (message) => {
        if (!success) return;
        success.textContent = message;
        success.classList.add('is-on');
      };

      if (endpoint) {
        fetch(endpoint, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          body: JSON.stringify({
            ...payload,
            _subject: kind === 'sponsor' ? 'VCHS Photography sponsorship inquiry' : 'VCHS Photography inquiry',
            _template: 'table',
            _captcha: 'false',
            ...(payload.email ? { _replyto: payload.email } : {}),
          }),
        })
          .then((response) => {
            if (!response.ok) throw new Error('send failed');
            return response.json().catch(() => ({}));
          })
          .then((res) => {
            if (res && String(res.success) === 'false') throw new Error('send failed');
            form.reset();
            show(
              kind === 'sponsor'
                ? 'Thank you. Your sponsorship inquiry was submitted. An officer will follow up through school-approved channels.'
                : 'Thank you. Your inquiry was submitted. An officer will follow up — this is not a confirmed booking.'
            );
          })
          .catch(() => {
            if (email) {
              const subject = encodeURIComponent(
                kind === 'sponsor' ? 'VCHS Photography sponsorship inquiry' : 'VCHS Photography inquiry'
              );
              window.location.href = `mailto:${email}?subject=${subject}&body=${encodeURIComponent(summary)}`;
              show(`We couldn’t send it directly, so your email app should open instead. If nothing opens, email ${email}.`);
              return;
            }
            show(
              `The form could not be delivered. Please message ${siteConfig.instagramHandle} or use the school contact page.`
            );
          });
        return;
      }

      if (email) {
        const subject = encodeURIComponent(
          kind === 'sponsor' ? 'VCHS Photography sponsorship inquiry' : 'VCHS Photography booking inquiry'
        );
        const body = encodeURIComponent(summary);
        window.location.href = `mailto:${email}?subject=${subject}&body=${body}`;
        show(
          `Your email app should open with the inquiry. If nothing opens, message ${siteConfig.instagramHandle}.`
        );
        return;
      }

      copyText(summary)
        .then(() => {
          show(
            `Summary copied. Paste it into a DM to ${siteConfig.instagramHandle}. Include which photographer you want, or “any available.” This form did not email the club.`
          );
        })
        .catch(() => {
          show(
            `Please message ${siteConfig.instagramHandle} on Instagram with your project details and photographer preference.`
          );
        });
    });
  });

  const impactRoot = document.querySelector('[data-impact]');
  if (impactRoot) {
    const impactUrl = impactRoot.dataset.impact.startsWith('../')
      ? '../data/impact.json'
      : 'data/impact.json';
    fetch(impactUrl)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (!data?.publish) {
          impactRoot.hidden = true;
          return;
        }
        const grid = impactRoot.querySelector('[data-impact-grid]');
        if (!grid) return;
        grid.replaceChildren(
          ...data.metrics
            .filter((m) => String(m.value || '').trim())
            .map((m) => {
              const el = document.createElement('article');
              el.className = 'metric';
              el.innerHTML = `<strong>${m.value}</strong><span>${m.label}</span>`;
              return el;
            })
        );
        impactRoot.hidden = !grid.children.length;
      })
      .catch(() => {
        impactRoot.hidden = true;
      });
  }

  const sponsorRoot = document.querySelector('[data-sponsors]');
  if (sponsorRoot) {
    const url = sponsorRoot.dataset.sponsors.startsWith('../')
      ? '../data/sponsors.json'
      : 'data/sponsors.json';
    fetch(url)
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (!data) return;
        const list = sponsorRoot.querySelector('[data-sponsor-list]');
        const note = sponsorRoot.querySelector('[data-sponsor-note]');
        if (note) note.textContent = data.intro || '';
        if (!list) return;
        if (!data.entries?.length) {
          list.innerHTML = data.seeking
            ? '<p class="lede">No public sponsors listed yet. Businesses interested in supporting shared gear or community projects can use the inquiry form below.</p>'
            : '';
          return;
        }
        list.replaceChildren(
          ...data.entries.map((s) => {
            const el = document.createElement('article');
            el.className = 'sponsor-card';
            const name = s.url
              ? `<a href="${s.url}" target="_blank" rel="noreferrer">${s.name}</a>`
              : s.name;
            el.innerHTML = `<h3>${name}</h3><p>${s.blurb || ''}</p>`;
            return el;
          })
        );
      })
      .catch(() => {});
  }
})();
