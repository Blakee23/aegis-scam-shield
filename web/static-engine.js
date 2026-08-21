/* Browser-only adapter for the public static demo. The Python policy remains authoritative. */
(() => {
  "use strict";
  const RULES = [
    ["payment_gift_card", "Gift card payment", 30, /gift\s*cards?|(?:apple|google play|steam|target) cards?/i, "Legitimate organizations do not demand payment by gift card."],
    ["payment_crypto", "Cryptocurrency payment", 27, /bitcoin\s*atm|bitcoin|crypto(?:currency)?/i, "Unexpected cryptocurrency demands are a high-risk payment pattern."],
    ["payment_transfer", "Hard-to-reverse transfer", 25, /wire transfer|western union|moneygram|zelle|cash app|venmo|send cash/i, "Scammers favor fast payment methods that are difficult to reverse."],
    ["move_money", "Move money to protect it", 34, /move (?:all |your )?money.{0,40}protect|safe account|secure account.{0,40}transfer/is, "A request to move money for protection is a hallmark of an imposter scam."],
    ["remote_access", "Remote device access", 32, /remote access|anydesk|teamviewer|screenconnect|ultraviewer|share (?:your )?screen|install (?:this |the )?(?:app|software)/i, "Remote access can let a stranger control the device and accounts."],
    ["sensitive_information", "Sensitive information request", 26, /password|passcode|pin number|verification code|one[- ]time code|social security|ssn|bank account|routing number|credit card number/i, "Unexpected requests for credentials or financial identity data are unsafe."],
    ["threat", "Threat or frightening consequence", 24, /arrest|warrant|jail|lawsuit|deport|police are coming|(?:benefits|account|social security).{0,20}(?:suspended|closed|frozen)/i, "Threats are used to stop people from slowing down and checking the story."],
    ["secrecy", "Demand for secrecy", 18, /(?:do not|don't) tell|keep (?:this|it) (?:a )?secret|stay on the (?:phone|line)/i, "Isolation prevents a trusted person from challenging the story."],
    ["urgency", "Artificial urgency", 13, /urgent|immediately|right now|act now|today only|within \d+ (?:minutes?|hours?)|before it(?:'s| is) too late/i, "Urgency reduces the time available to verify independently."],
    ["family_imposter", "Family emergency impersonation", 18, /grandson|granddaughter|grandchild|nephew|niece|(?:your son|your daughter|family member).{0,50}(?:emergency|jail|hospital|accident)/is, "Emergency family stories are commonly used to trigger fast payment."],
    ["authority_imposter", "Authority or business impersonation", 12, /irs|fbi|social security administration|medicare|police department|(?:bank|amazon|microsoft|apple) (?:security|support|fraud|representative|agent)/i, "Verify a claimed identity through a separately sourced channel."],
    ["prize_refund", "Unexpected prize or refund", 18, /you(?:'ve| have)? won|winner|lottery|sweepstakes|prize|unexpected refund|claim your (?:money|reward|prize)/i, "Unexpected rewards are often used to justify fees or collect information."],
    ["romance_investment", "Relationship-based investment request", 26, /online boyfriend|online girlfriend|romantic partner|(?:dating app|new online friend).{0,80}(?:invest|money|crypto)/is, "A new relationship combined with money or investing is high risk."],
    ["suspicious_link", "Unsolicited link", 14, /https?:\/\/|www\.|(?:bit\.ly|tinyurl\.com|t\.co)\//i, "Unexpected links may lead to credential theft or malware."]
  ];
  const DEMOS = [
    {id:"bank-safe-account",title:"Bank security safe-account call",input:{channel:"phone",claimed_identity:"Bank security department",requested_action:"Move money to a safe account",description:"The caller said my account will be frozen. This is urgent and I must move my money to a safe account right now."}},
    {id:"grandchild-gift-cards",title:"Grandchild emergency",input:{channel:"phone",claimed_identity:"My grandson",requested_action:"Buy gift cards for bail",description:"My grandson says he is in jail and needs gift cards immediately. He told me not to tell his parents."}},
    {id:"appointment-reminder",title:"Routine appointment reminder",input:{channel:"phone",claimed_identity:"My doctor's office",requested_action:"Confirm an appointment",description:"My regular doctor's office reminded me about Tuesday's scheduled appointment and said to call the number on my appointment card."}}
  ];
  const storageKey = "aegis:static-assessments";
  const load = () => JSON.parse(localStorage.getItem(storageKey) || "[]");
  const save = (items) => localStorage.setItem(storageKey, JSON.stringify(items.slice(0, 100)));
  const evidence = (text, match) => {
    const start = Math.max(0, match.index - 42), end = Math.min(text.length, match.index + match[0].length + 42);
    return `${start ? "…" : ""}${text.slice(start, end).replace(/\s+/g, " ")}${end < text.length ? "…" : ""}`;
  };

  function analyze(input) {
    const text = `${input.description || ""}\n${input.claimed_identity || ""}\n${input.requested_action || ""}`.toLowerCase();
    const indicators = RULES.flatMap(([code,label,weight,pattern,explanation]) => {
      const match = pattern.exec(text); pattern.lastIndex = 0;
      return match ? [{code,label,category:"policy",weight,evidence:evidence(text,match),explanation}] : [];
    });
    const add = (code,label,weight,explanation) => indicators.push({code,label,category:"exposure",weight,evidence:explanation,explanation});
    if (input.caller_still_connected) add("contact_active","Contact is still active",8,"End the interaction to create time for independent verification.");
    if (input.clicked_link_or_installed_software) add("device_exposure","Link opened or software installed",38,"The device may need a trusted technical check.");
    if (input.shared_credentials_or_codes) add("credential_exposure","Credentials or verification code shared",40,"Affected accounts need prompt protection.");
    if (input.sent_money) add("financial_exposure","Money already sent",44,"Immediate provider contact may improve the chance of recovery.");
    if (input.money_or_information_shared && !input.clicked_link_or_installed_software && !input.shared_credentials_or_codes && !input.sent_money) add("exposure_occurred","Money or information already shared",38,"Possible loss or exposure requires human follow-up.");
    const codes = new Set(indicators.map((item) => item.code));
    const payments = ["payment_gift_card","payment_crypto","payment_transfer","move_money"];
    const hasPayment = payments.some((code) => codes.has(code));
    let bonus = 0;
    if (codes.has("urgency") && hasPayment) bonus += 10;
    if (codes.has("threat") && hasPayment) bonus += 16;
    if (codes.has("prize_refund") && hasPayment) bonus += 22;
    if (codes.has("authority_imposter") && codes.has("threat")) bonus += 10;
    if (codes.has("family_imposter") && hasPayment) bonus += 8;
    if (codes.has("remote_access") && codes.has("sensitive_information")) bonus += 10;
    if (codes.has("secrecy") && codes.size >= 3) bonus += 6;
    const base = indicators.reduce((total,item) => total + item.weight, 0);
    const total = Math.min(100, base + bonus);
    const level = total >= 70 ? "critical" : total >= 42 ? "high" : total >= 14 ? "guarded" : "low";
    const exposureCodes = ["exposure_occurred","device_exposure","credential_exposure","financial_exposure"];
    const exposure = exposureCodes.some((code) => codes.has(code));
    const escalation = level === "critical" || exposure;
    const steps = level === "low" ? ["If anything feels unusual, pause before replying or taking action.","Verify the sender through a phone number, website, or person you already trust.","Do not share passwords, verification codes, or financial information by message."] : ["Pause now. Do not pay, click a link, call the supplied number, or share more information.","Verify the story independently using contact information from a statement, card, or official website.","Tell a trusted person or community staff member what happened before taking another step."];
    if (codes.has("contact_active")) steps.unshift("End the call or conversation now. You do not need to explain, argue, or stay connected.");
    if (codes.has("remote_access")) steps.push("End any remote-control session and get help from a trusted technician using a separate device if possible.");
    if (codes.has("device_exposure")) steps.push("Disconnect the affected device from the internet, then ask a trusted technician to check it before banking or passwords.");
    if (codes.has("credential_exposure")) steps.push("Using a different trusted device, change affected passwords and tell the account provider that a code or credential was shared.");
    if (codes.has("financial_exposure")) steps.push("Call the bank, card issuer, gift-card company, or transfer service now using a known-good number; report fraud and ask whether payment can be reversed.");
    if (exposure) steps.push("Preserve messages, receipts, phone numbers, and transaction details for the human reviewer.");
    if (["high","critical"].includes(level)) steps.push("In the United States, suspected fraud can be reported at ReportFraud.ftc.gov.");
    const reason = codes.has("financial_exposure") ? "Possible financial loss requires immediate provider contact and prompt human follow-up." : codes.has("credential_exposure") ? "Possible account exposure requires prompt account protection and human follow-up." : codes.has("device_exposure") ? "Possible device exposure requires a trusted technical check and human follow-up." : exposure ? "Possible financial or identity exposure requires prompt human follow-up." : level === "critical" ? "The combined indicators crossed the critical-risk human-review threshold." : "Automated human review is not required, but independent verification is still recommended.";
    const id = `ags_demo_${crypto.randomUUID().slice(0,8)}`;
    const item = {assessment_id:id,created_at:new Date().toISOString(),policy_version:"2026.08.2-static",case:{...input,description:(input.description||"").replace(/\b\d{3}-\d{2}-\d{4}\b/g,"[REDACTED SSN]").replace(/\b(?:\d[ -]*?){13,19}\b/g,"[REDACTED CARD NUMBER]")},indicators,score:{base_score:base,synergy_bonus:bonus,total_score:total,risk_level:level,confidence:Math.min(.98,.62+.055*indicators.length),reasons:[]},narrative:{summary:indicators.length ? `Aegis found ${indicators.length} warning sign${indicators.length===1?"":"s"}. Pause and verify independently before taking another action.` : "No strong warning sign matched, but unexpected contact should still be verified independently.",plain_language_reason:indicators.length ? `The strongest matched signal is ${indicators.sort((a,b)=>b.weight-a.weight)[0].label.toLowerCase()}.` : "The description did not match a strong policy signal.",questions_to_verify:[],provider:"browser-template"},safety_steps:steps,escalation_required:escalation,escalation_reason:reason,trace:[{step:1,component:"browser_indicator_extractor",status:"complete",duration_ms:0,detail:"Pattern and context signals extracted locally"},{step:2,component:"risk_policy",status:"complete",duration_ms:0,detail:"Versioned weights and combination rules applied"},{step:3,component:"safety_policy",status:"complete",duration_ms:0,detail:"Policy-locked safety plan produced"},{step:4,component:"browser_template",status:"complete",duration_ms:0,detail:"Offline plain-language narrative generated"},{step:5,component:"human_review_gate",status:escalation?"required":"not_required",duration_ms:0,detail:reason}],review:null};
    const items = load(); items.unshift(item); save(items); return item;
  }

  async function api(path, options = {}) {
    const clean = path.replace(/^\.?\//, "");
    if (clean === "api/config") return {provider:"browser-template",model:"deterministic",policy_version:"2026.08.2-static"};
    if (clean === "api/metrics") return {cases:15,exact_risk_accuracy:1,dangerous_case_recall:1,escalation_accuracy:1,policy_version:"2026.08.2"};
    if (clean === "api/demo-cases") return {cases:DEMOS};
    if (clean.startsWith("api/assessments") && !options.method) return {assessments:load()};
    if (clean === "api/analyze" && options.method === "POST") return analyze(JSON.parse(options.body));
    const reviewMatch = clean.match(/^api\/assessments\/([^/]+)\/review$/);
    if (reviewMatch && options.method === "POST") {
      const body = JSON.parse(options.body), items = load(), item = items.find((candidate) => candidate.assessment_id === reviewMatch[1]);
      if (!item) throw new Error("Assessment not found");
      if (!body.reviewer || body.reviewer.trim().length < 2) throw new Error("A reviewer name or role is required.");
      item.review = {...body,reviewed_at:new Date().toISOString()}; save(items); return item;
    }
    throw new Error("Static demo endpoint not found");
  }

  window.AegisStatic = {api, enabled: location.hostname.endsWith("github.io") || location.protocol === "file:"};
})();
