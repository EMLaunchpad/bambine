/* Bambine — interacties. Geen dependencies, progressief verbeterend. */
(function () {
  "use strict";

  var reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var $ = function (s, c) { return (c || document).querySelector(s); };
  var $$ = function (s, c) { return Array.prototype.slice.call((c || document).querySelectorAll(s)); };

  /* 1. Reveal bij scrollen ------------------------------------------------- */
  var revealables = $$("[data-reveal]");
  if (!("IntersectionObserver" in window) || reduced) {
    revealables.forEach(function (el) { el.classList.add("is-in"); });
  } else {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) { e.target.classList.add("is-in"); io.unobserve(e.target); }
      });
    }, { rootMargin: "0px 0px -10% 0px", threshold: 0.06 });
    var inBeeld = [];
    revealables.forEach(function (el) {
      if (!el.style.getPropertyValue("--d") && el.parentElement) {
        var sib = Array.prototype.indexOf.call(el.parentElement.children, el);
        el.style.setProperty("--d", Math.min(sib, 5) * 90 + "ms");
      }
      /* Wat bij het laden al in beeld staat, wacht niet op de observer: die
         vuurt niet altijd meteen (bv. in een tabblad op de achtergrond). */
      var r = el.getBoundingClientRect();
      if (r.top < window.innerHeight && r.bottom > 0) inBeeld.push(el);
      else io.observe(el);
    });
    setTimeout(function () {
      inBeeld.forEach(function (el) { el.classList.add("is-in"); });
    }, 40);
  }

  /* 2. Kop en mobiele actiebalk ------------------------------------------- */
  var header = $(".site-header");
  var actionBar = $(".action-bar");
  var cover = $(".hero-cover");
  var lastY = window.scrollY;

  /* De hero schuift onder de kop door; die hoogte moet de stijl kennen. */
  function meetKop() {
    if (header) document.documentElement.style.setProperty("--header-h", header.offsetHeight + "px");
  }
  meetKop();
  window.addEventListener("resize", meetKop, { passive: true });

  function onScroll() {
    var y = window.scrollY;
    if (header) {
      header.classList.toggle("is-stuck", y > 12);
      /* Doorzichtige kop zolang die nog over het hero-beeld staat. */
      if (cover) header.classList.toggle("is-over", y < cover.offsetHeight - header.offsetHeight * 1.5);
    }
    if (actionBar) actionBar.classList.toggle("is-on", y > 520 || (y > 200 && y < lastY));
    lastY = y;
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* 3. Mobiel menu --------------------------------------------------------- */
  var drawer = $("#drawer");
  var openBtn = $(".nav-toggle");
  function setDrawer(open) {
    if (!drawer) return;
    drawer.dataset.open = open ? "true" : "false";
    drawer.setAttribute("aria-hidden", open ? "false" : "true");
    if (openBtn) openBtn.setAttribute("aria-expanded", open ? "true" : "false");
    document.documentElement.style.overflow = open ? "hidden" : "";
    /* Alles buiten het menu is onbereikbaar zolang het open is (focus blijft in het menu).
       De drawer staat naast de header in <body>, niet erin. Bij sluiten gaat inert eerst
       weg, anders kan de menuknop geen focus krijgen. */
    $$("body > .skip-link, body > .site-header, body > main, body > .site-footer, body > .action-bar")
      .forEach(function (el) { el.inert = open; });
    /* Pas focussen als het menu zichtbaar is; een verborgen element neemt geen focus. */
    if (open) setTimeout(function () { var f = $(".drawer-close", drawer); if (f) f.focus(); }, 60);
    else if (openBtn) openBtn.focus();
  }
  if (openBtn) openBtn.addEventListener("click", function () { setDrawer(drawer.dataset.open !== "true"); });
  $$("[data-drawer-close]").forEach(function (b) { b.addEventListener("click", function () { setDrawer(false); }); });
  if (drawer) $$("a", drawer).forEach(function (a) { a.addEventListener("click", function () { setDrawer(false); }); });
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && drawer && drawer.dataset.open === "true") setDrawer(false);
  });

  /* 4. Veelgestelde vragen ------------------------------------------------- */
  $$(".faq-item").forEach(function (item) {
    var q = $(".faq-q", item);
    if (!q) return;
    q.addEventListener("click", function () {
      var open = item.classList.contains("is-open");
      var group = item.closest(".faq");
      if (group && !open) {
        $$(".faq-item.is-open", group).forEach(function (o) {
          o.classList.remove("is-open");
          $(".faq-q", o).setAttribute("aria-expanded", "false");
        });
      }
      item.classList.toggle("is-open", !open);
      q.setAttribute("aria-expanded", !open ? "true" : "false");
    });
  });

  /* 5. Kaart: Google Maps pas laden na een klik ---------------------------- */
  $$(".map").forEach(function (map) {
    var btn = $(".map-load", map);
    if (!btn) return;
    btn.addEventListener("click", function () {
      var frame = document.createElement("iframe");
      frame.src = map.getAttribute("data-map");
      frame.title = "Kaart: Bambine, Michiel Jansplein 28/b2 in Lommel";
      frame.loading = "lazy";
      frame.referrerPolicy = "no-referrer-when-downgrade";
      map.appendChild(frame);
      map.classList.add("is-loaded");
      frame.focus();
    });
  });

  /* 6. Cadeaubon: digitaal of fysiek -------------------------------------- */
  var keuzes = $$('input[name="bon-soort"]');
  var panelen = $$("[data-paneel]");

  /* Het checkout-script zoekt de div vlak vóór zichzelf, dus het komt direct
     achter [data-gc-id]. Het weegt veel (scripts en fonts van derden), dus pas laden
     als digitaal gekozen is én het blok bijna in beeld komt. */
  var bonObserver = null;
  function laadCheckout() {
    var box = $(".bon-embed");
    if (!box || box.dataset.geladen) return;
    box.dataset.geladen = "1";
    if (bonObserver) { bonObserver.disconnect(); bonObserver = null; }
    var doel = $("[data-gc-id]", box);
    var s = document.createElement("script");
    s.src = box.getAttribute("data-gc-src");
    s.async = true;
    /* Het checkout-script maakt de iframe pas later aan: wacht erop (MutationObserver),
       geef ze een Nederlandse titel en haal de laadmelding pas weg als de iframe geladen
       is. Na 10 seconden verdwijnt de melding hoe dan ook. De iframe-resizer van de
       checkout zet de titel na het laden terug op "FastPayDirect Payment Link"; die
       zetten we telkens terug. */
    var TITEL = "Digitale cadeaubon van Bambine bestellen";
    s.onload = function () {
      var klaar = function () {
        var f = $("iframe", box);
        if (!f) return false;
        f.title = TITEL;
        new MutationObserver(function () { if (f.title !== TITEL) f.title = TITEL; })
          .observe(f, { attributes: true, attributeFilter: ["title"] });
        f.addEventListener("load", function () { box.classList.add("is-geladen"); });
        return true;
      };
      var mo = null;
      if (!klaar()) {
        mo = new MutationObserver(function () { if (klaar()) { mo.disconnect(); mo = null; } });
        mo.observe(box, { childList: true, subtree: true });
      }
      setTimeout(function () {
        if (mo) mo.disconnect();
        box.classList.add("is-geladen");
      }, 10000);
    };
    doel.parentNode.insertBefore(s, doel.nextSibling);
  }

  /* meteen: wie via #digitaal binnenkomt of zelf kiest, krijgt de checkout direct.
     Bij het laden (digitaal staat standaard aan) wacht ze tot het blok binnen 600px komt. */
  function toonBon(soort, scrollen, meteen) {
    keuzes.forEach(function (k) { k.checked = k.value === soort; });
    panelen.forEach(function (p) { p.hidden = p.getAttribute("data-paneel") !== soort; });
    if (soort === "digitaal") {
      var box = $(".bon-embed");
      if (box && "IntersectionObserver" in window && !scrollen && !meteen) {
        if (!bonObserver && !box.dataset.geladen) {
          bonObserver = new IntersectionObserver(function (es) {
            if (es.some(function (e) { return e.isIntersecting; })) laadCheckout();
          }, { rootMargin: "600px 0px" });
          bonObserver.observe(box);
        }
      } else laadCheckout();
    }
    if (scrollen) {
      var sectie = $("#bestellen");
      if (sectie) sectie.scrollIntoView({ behavior: reduced ? "auto" : "smooth" });
    }
  }

  if (keuzes.length) {
    keuzes.forEach(function (k) {
      k.addEventListener("change", function () {
        toonBon(k.value, false, true);
        if (history.replaceState) history.replaceState(null, "", "#" + k.value);
      });
    });
    /* #digitaal of #fysiek in de link opent meteen de juiste keuze */
    var volgHash = function () {
      var h = window.location.hash.replace("#", "");
      if (h === "digitaal" || h === "fysiek") { toonBon(h, true, true); return true; }
      return false;
    };
    window.addEventListener("hashchange", volgHash);
    if (!volgHash()) toonBon((keuzes.filter(function (k) { return k.checked; })[0] || keuzes[0]).value, false);
  }

  /* Fysieke bon: een behandeling betaal je online via de betaallink uit de
     keuzelijst (data-link, data-prijs, data-totaal komen uit build.py). Voor een
     eigen bedrag maakt het formulier een ingevulde mail klaar. */
  var form = $(".bon-form");
  if (form) {
    var wat = $("#bon-wat", form);
    var bedragVeld = $("[data-bedrag]", form);
    var bedrag = $("#bon-bedrag", form);
    var status = $(".bon-status", form);
    var betaal = $("[data-betaal]", form);
    var eigenBlok = $("[data-eigen]", form);
    var verzending = $("[data-verzending]", form);

    var werkBij = function () {
      var opt = wat.options[wat.selectedIndex];
      var link = opt ? opt.getAttribute("data-link") : "";
      var eigen = wat.value === "bedrag";
      if (betaal) {
        betaal.hidden = !link;
        if (link) {
          var totaal = "€ " + opt.getAttribute("data-totaal");
          /* Naam van de behandeling ook hier: op een smalle gsm valt ze weg in de keuzelijst. */
          $("[data-bon-naam]", betaal).textContent = "Cadeaubon: " + opt.textContent.split(" · ")[0];
          $("[data-bon-waarde]", betaal).textContent = "€ " + opt.getAttribute("data-prijs");
          $("[data-bon-totaal]", betaal).textContent = totaal;
          $("[data-bon-knop]", betaal).textContent = "Betaal " + totaal + " online";
          $("[data-bon-link]", betaal).href = link;
        }
      }
      if (eigenBlok) eigenBlok.hidden = !eigen;
      bedragVeld.hidden = !eigen;
      bedrag.required = eigen;
      return eigen;
    };
    wat.addEventListener("change", function () { if (werkBij()) bedrag.focus(); });
    /* Terug van de betaalpagina: de browser zet de keuze terug, het totaal volgt. */
    window.addEventListener("pageshow", werkBij);
    werkBij();

    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var velden = $$("input, select, textarea", form);
      velden.forEach(function (v) {
        v.removeAttribute("aria-invalid");
        var d = (v.getAttribute("aria-describedby") || "").replace(/\bbon-status\b/g, "").trim();
        if (d) v.setAttribute("aria-describedby", d); else v.removeAttribute("aria-describedby");
      });
      /* Velden in een verborgen blok tellen niet mee. */
      var fout = velden.filter(function (v) {
        return !v.closest("[hidden]") && !v.checkValidity();
      });
      if (fout.length) {
        fout.forEach(function (v) {
          v.setAttribute("aria-invalid", "true");
          /* De melding hoort bij het veld: een schermlezer leest ze bij focus voor. */
          v.setAttribute("aria-describedby", ((v.getAttribute("aria-describedby") || "") + " bon-status").trim());
        });
        status.textContent = "Vul de verplichte velden in.";
        fout[0].focus();
        return;
      }
      var waarde = function (id) { var el = $(id, form); return el ? el.value.trim() : ""; };
      var cadeau = wat.value === "bedrag"
        ? "Een bedrag van € " + waarde("#bon-bedrag") +
          (verzending ? " (+ " + verzending.textContent.trim() + " verzending)" : "")
        : wat.value;
      var regels = [
        "Dag Ine,",
        "",
        "Ik wil graag een fysieke cadeaubon bestellen.",
        "",
        "Cadeau: " + cadeau,
        "",
        "Leveradres:",
        waarde("#bon-ontvanger") || waarde("#bon-naam"),
        waarde("#bon-straat"),
        waarde("#bon-postcode") + " " + waarde("#bon-gemeente"),
        "",
        "Naam: " + waarde("#bon-naam"),
        "E-mail: " + waarde("#bon-mail")
      ];
      if (waarde("#bon-tel")) regels.push("Telefoon: " + waarde("#bon-tel"));
      if (waarde("#bon-noot")) regels.push("", "Opmerking: " + waarde("#bon-noot"));
      regels.push("", "Groetjes,", waarde("#bon-naam"));
      window.location.href = "mailto:info@bambine.be?subject=" +
        encodeURIComponent("Aanvraag fysieke cadeaubon") +
        "&body=" + encodeURIComponent(regels.join("\n"));
      status.textContent = "Je mailprogramma opent met je aanvraag. Verstuur die mail om te bestellen. " +
        "Opent er niets? Mail dan naar info@bambine.be of bel +32 474 78 26 91.";
    });
  }

  /* 7. Online reserveren --------------------------------------------------- */
  /* form_embed.js verbergt de agenda tot die laat weten dat ze geladen is. Komt
     dat bericht niet door (bv. op een domein dat het boekingssysteem niet kent),
     dan blijft het vak leeg. Na een paar seconden tonen we de agenda daarom toch. */
  var boeking = $(".boeking iframe");
  if (boeking) {
    setTimeout(function () {
      if (window.getComputedStyle(boeking).opacity !== "0") return;
      boeking.style.opacity = "1";
      boeking.style.visibility = "visible";
      boeking.style.pointerEvents = "auto";
      boeking.style.position = "";
      boeking.style.left = "";
    }, 4000);
  }

  /* 8. Jaartal ------------------------------------------------------------ */
  $$("[data-year]").forEach(function (el) { el.textContent = new Date().getFullYear(); });
})();
