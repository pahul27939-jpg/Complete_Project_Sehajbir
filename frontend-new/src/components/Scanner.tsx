"use client";
import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { 
  Search, 
  ShieldAlert, 
  ShieldCheck, 
  Loader2, 
  Globe, 
  Lock, 
  Fingerprint, 
  Cpu,
  Info,
  AlertTriangle,
  ExternalLink,
  ShieldX,
  Clock,
  MapPin,
  Eye,
  CheckCircle2,
  XCircle,
  AlertCircle
} from "lucide-react";

// --- Sub-components ---

const RadarPulse = () => (
  <div className="relative w-48 h-48 mx-auto mb-8 flex items-center justify-center">
    <motion.div 
      initial={{ scale: 0.8, opacity: 0 }}
      animate={{ scale: [1, 1.5, 2], opacity: [0.5, 0.2, 0] }}
      transition={{ duration: 2, repeat: Infinity, ease: "easeOut" }}
      className="absolute w-full h-full border-2 border-purple-500 rounded-full"
    />
    <motion.div 
      initial={{ scale: 0.8, opacity: 0 }}
      animate={{ scale: [1, 1.3, 1.8], opacity: [0.6, 0.3, 0] }}
      transition={{ duration: 2, repeat: Infinity, ease: "easeOut", delay: 0.5 }}
      className="absolute w-full h-full border border-purple-400 rounded-full"
    />
    <div className="relative z-10 w-24 h-24 bg-zinc-900 rounded-full border border-purple-500/50 flex items-center justify-center overflow-hidden">
        <motion.div 
            animate={{ rotate: 360 }}
            transition={{ duration: 4, repeat: Infinity, ease: "linear" }}
            className="absolute inset-0 bg-gradient-to-tr from-purple-500/20 to-transparent origin-center"
        />
        <Search className="text-purple-500 relative z-20" size={32} />
    </div>
  </div>
);

const RiskScoreCircle = ({ score }: { score: number }) => {
  const [displayScore, setDisplayScore] = useState(0);
  
  useEffect(() => {
    const timeout = setTimeout(() => setDisplayScore(score), 200);
    return () => clearTimeout(timeout);
  }, [score]);

  // Color mapping
  const color = score > 70 ? "#ef4444" : score > 30 ? "#f59e0b" : "#10b981";

  return (
    <div className="relative w-48 h-48 flex items-center justify-center">
      <svg className="w-full h-full transform -rotate-90">
        <circle
          cx="96"
          cy="96"
          r="88"
          stroke="currentColor"
          strokeWidth="12"
          fill="transparent"
          className="text-zinc-800"
        />
        <motion.circle
          cx="96"
          cy="96"
          r="88"
          stroke={color}
          strokeWidth="12"
          fill="transparent"
          strokeDasharray={2 * Math.PI * 88}
          initial={{ strokeDashoffset: 2 * Math.PI * 88 }}
          animate={{ strokeDashoffset: 2 * Math.PI * 88 * (1 - displayScore / 100) }}
          transition={{ duration: 1.5, ease: "easeOut" }}
          strokeLinecap="round"
        />
      </svg>
      <div className="absolute text-center">
        <span className="text-4xl font-extrabold" style={{ color }}>{displayScore}%</span>
        <p className="text-[10px] text-gray-500 uppercase tracking-widest font-bold mt-1">Risk Factor</p>
      </div>
    </div>
  );
};

// --- Main Scanner Component ---

export default function Scanner() {
  const [input, setInput] = useState("");
  const [result, setResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const API_BASE_URL = "http://localhost:8080";

  const handleScan = async () => {
    if (!input) return;
    
    setLoading(true);
    setResult(null);
    setError("");
    
    try {
      const response = await fetch(`${API_BASE_URL}/api/scan`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ 
          url: input, 
          js_trace: "",
          include_explanation: true 
        })
      });
      
      if (!response.ok) throw new Error("API request failed");
      
      const data = await response.json();
      setResult(data);
    } catch (err) {
      console.error(err);
      setError("Failed to connect to detection engine. Is the server running?");
      // Mock for development
      setResult({ 
          threat_score: 85, 
          verdict: "PHISHING",
          confidence: 0.92,
          fusion_explanation: "This URL mimics a banking domain and uses suspicious redirects with an untrusted SSL certificate.",
          domain_age: 3,
          url: input,
          ssl_result: { valid: false, issuer: "Self-Signed", domain_match: false },
          vt_result: { malicious: 12, total_engines: 95 },
          gsb_result: { is_safe: false },
          layer5_result: { login_form_suspicion: 40, brand_impersonation_suspicion: 60 },
          ai_result: { url_flags: { punycode: true, shortener: false } }
      });
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (event: React.KeyboardEvent<HTMLInputElement>) => {
    if (event.key === "Enter") {
      handleScan();
    }
  };

  return (
    <section id="scanner" className="py-20 px-4 max-w-6xl mx-auto scroll-mt-20">
      <motion.div
        initial={{ opacity: 0, scale: 0.98 }}
        whileInView={{ opacity: 1, scale: 1 }}
        viewport={{ once: true }}
        className="bg-zinc-900 border border-white/5 p-8 md:p-12 rounded-[3rem] shadow-2xl relative overflow-hidden"
      >
        <div className="relative z-20">
            <h2 className="text-4xl font-bold mb-4 text-center">Threat Intelligence Engine</h2>
            <p className="text-gray-400 mb-10 text-center max-w-2xl mx-auto">Analyze URLs against our multi-channel neural network and real-time security signals.</p>

            <div className="flex flex-col md:flex-row justify-center gap-4 mb-12">
            <div className="relative flex-1">
                <div className="absolute left-6 top-1/2 -translate-y-1/2 text-gray-500">
                <Search size={22} />
                </div>
                <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Enter URL to scan"
                className="pl-14 pr-6 py-5 w-full rounded-2xl bg-black border border-white/10 focus:border-purple-500 outline-none transition-all text-white text-lg shadow-inner"
                />
            </div>

            <button
                onClick={handleScan}
                disabled={loading}
                className="bg-purple-600 hover:bg-purple-700 disabled:opacity-50 disabled:cursor-not-allowed hover-glow px-12 py-5 rounded-2xl font-bold transition-all flex items-center justify-center gap-3 min-w-[180px] text-lg"
            >
                {loading ? <Loader2 className="animate-spin" /> : "Initiate Scan"}
            </button>
            </div>

            {loading && (
                <motion.div 
                    initial={{ opacity: 0 }} 
                    animate={{ opacity: 1 }} 
                    className="py-12 flex flex-col items-center"
                >
                    <RadarPulse />
                    <p className="text-purple-400 font-bold tracking-widest uppercase animate-pulse">Scanning Neural Layers...</p>
                    <div className="mt-4 flex gap-2 text-xs text-gray-500">
                        <span>SSL Check</span> • <span>ML Analysis</span> • <span>WHOIS Info</span>
                    </div>
                </motion.div>
            )}

            {error && <p className="mt-4 text-red-400 text-sm text-center">{error}</p>}

            <AnimatePresence>
            {result && !loading && (
                <motion.div
                initial={{ opacity: 0, y: 30 }}
                animate={{ opacity: 1, y: 0 }}
                className="space-y-8"
                >
                {/* 1. VERDICT BANNER & CIRCULAR HUB */}
                <div className="flex flex-col lg:flex-row gap-8 items-center justify-between p-8 rounded-[2.5rem] bg-black/40 border border-white/5">
                    <div className="flex-1 text-center lg:text-left space-y-4">
                        <div className={`inline-flex items-center gap-3 px-8 py-4 rounded-full font-black text-3xl transition-all shadow-xl ${
                            result.threat_score > 70 ? "bg-red-500 text-white shadow-red-500/20" : 
                            result.threat_score > 30 ? "bg-amber-500 text-white shadow-amber-500/20" : 
                            "bg-green-500 text-white shadow-green-500/20"
                        }`}>
                            {result.threat_score > 70 ? <ShieldX size={36} /> : 
                             result.threat_score > 30 ? <AlertTriangle size={36} /> : 
                             <ShieldCheck size={36} />}
                            {result.verdict}
                        </div>
                        <h3 className="text-2xl font-bold">Confidence: {(result.confidence * 100).toFixed(0)}%</h3>
                        <p className="text-gray-400 text-lg italic leading-relaxed max-w-xl">
                            "{result.fusion_explanation?.replace(/Final decision:.*$/, '').trim()}"
                        </p>
                    </div>
                    <RiskScoreCircle score={result.threat_score} />
                </div>

                {/* 2. BENTO INTEL GRID */}
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {/* Domain Card */}
                    <div className="bg-black/40 p-6 rounded-[2rem] border border-white/5 hover:border-white/10 transition-all">
                         <h5 className="text-xs uppercase tracking-[0.2em] text-gray-500 font-black mb-6 flex items-center gap-2">
                             <Clock size={16} className="text-purple-500" /> Domain Insights
                          </h5>
                          <div className="space-y-4">
                            <div className="flex justify-between items-center bg-zinc-900/50 p-4 rounded-2xl">
                                <span className="text-sm text-gray-400">Creation Age</span>
                                <span className={`font-bold ${result.domain_age < 30 ? "text-red-400" : "text-green-400"}`}>
                                    {result.domain_age} Days
                                </span>
                            </div>
                            <div className="flex justify-between items-center bg-zinc-900/50 p-4 rounded-2xl">
                                <span className="text-sm text-gray-400">Status</span>
                                <span className="font-bold text-gray-200">
                                    {result.domain_age < 7 ? "⚠️ Critical New" : "Established"}
                                </span>
                            </div>
                          </div>
                    </div>

                    {/* SSL Card */}
                    <div className="bg-black/40 p-6 rounded-[2rem] border border-white/5 hover:border-white/10 transition-all">
                         <h5 className="text-xs uppercase tracking-[0.2em] text-gray-500 font-black mb-6 flex items-center gap-2">
                             <Lock size={16} className="text-purple-500" /> Security Status
                          </h5>
                          <div className="space-y-4">
                            <div className="flex justify-between items-center bg-zinc-900/50 p-4 rounded-2xl">
                                <span className="text-sm text-gray-400">Connection</span>
                                <span className={`font-bold ${result.ssl_result?.valid ? "text-green-400" : "text-red-400"}`}>
                                    {result.ssl_result?.valid ? "HTTPS Secure" : "Insecure HTTP"}
                                </span>
                            </div>
                            <div className="flex justify-between items-center bg-zinc-900/50 p-4 rounded-2xl">
                                <span className="text-sm text-gray-400">SSL Issuer</span>
                                <span className="font-bold text-gray-200 text-xs truncate max-w-[120px]">
                                    {result.ssl_result?.issuer || "N/A"}
                                </span>
                            </div>
                          </div>
                    </div>

                    {/* Threat Intel Card */}
                    <div className="bg-black/40 p-6 rounded-[2rem] border border-white/5 hover:border-white/10 transition-all">
                         <h5 className="text-xs uppercase tracking-[0.2em] text-gray-500 font-black mb-6 flex items-center gap-2">
                             <Globe size={16} className="text-purple-500" /> DB Analytics
                          </h5>
                          <div className="space-y-4">
                            <div className="flex justify-between items-center bg-zinc-900/50 p-4 rounded-2xl">
                                <span className="text-sm text-gray-400">VirusTotal Hits</span>
                                <span className={`font-bold ${result.vt_result?.malicious > 0 ? "text-red-400" : "text-green-400"}`}>
                                    {result.vt_result?.malicious || 0}/{result.vt_result?.total_engines || 0}
                                </span>
                            </div>
                            <div className="flex justify-between items-center bg-zinc-900/50 p-4 rounded-2xl">
                                <span className="text-sm text-gray-400">Google Safe</span>
                                <span className={`font-bold ${result.gsb_result?.is_safe === false ? "text-red-400" : "text-green-400"}`}>
                                    {result.gsb_result?.is_safe === false ? "Flagged" : "Verified"}
                                </span>
                            </div>
                          </div>
                    </div>
                </div>

                {/* 3. SCREENSHOT & AI DETAILS */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    {/* AI Decision Factors */}
                    <div className="bg-black/40 p-8 rounded-[2.5rem] border border-white/5">
                        <div className="flex items-center gap-3 mb-6">
                            <div className="p-2 bg-purple-500/20 rounded-xl text-purple-400"><Cpu size={24}/></div>
                            <h4 className="text-xl font-bold">Heuristic Reasoning</h4>
                        </div>
                        <div className="space-y-4 text-sm font-medium text-gray-400">
                            {result.explanation && Object.entries(result.explanation).length > 0 ? (
                                Object.entries(result.explanation)
                                    .sort(([,a]:any, [,b]:any) => b - a)
                                    .map(([feature, val]:any, idx) => (
                                    <div key={idx} className="flex items-center gap-4 bg-zinc-900/30 p-4 rounded-2xl border border-white/5">
                                        <div className="w-12 h-12 rounded-full border border-purple-500/30 flex items-center justify-center text-xs font-bold text-purple-300">
                                            {val.toFixed(2)}
                                        </div>
                                        <span className="text-sm font-medium text-gray-300 capitalize">{feature.replace(/_/g, ' ')}</span>
                                        <div className="ml-auto w-24 h-2 bg-zinc-800 rounded-full overflow-hidden">
                                            <div className="h-full bg-purple-500" style={{ width: `${Math.abs(val) * 100}%` }} />
                                        </div>
                                    </div>
                                ))
                            ) : (
                                <div className="space-y-3">
                                   <div className="flex justify-between items-center bg-zinc-900/40 p-3 rounded-xl border border-white/5">
                                       <span className="flex items-center gap-2"><Globe size={14}/> Punycode Check</span>
                                       <span className={result.ai_result?.url_flags?.punycode ? "text-red-400" : "text-green-400"}>
                                           {result.ai_result?.url_flags?.punycode ? "Detected" : "Clean"}
                                       </span>
                                   </div>
                                   <div className="flex justify-between items-center bg-zinc-900/40 p-3 rounded-xl border border-white/5">
                                       <span className="flex items-center gap-2"><Fingerprint size={14}/> Homograph Attack</span>
                                       <span className={result.ai_result?.url_flags?.homograph ? "text-red-400" : "text-green-400"}>
                                           {result.ai_result?.url_flags?.homograph ? "Detected" : "Secure"}
                                       </span>
                                   </div>
                                   <div className="flex justify-between items-center bg-zinc-900/40 p-3 rounded-xl border border-white/5">
                                       <span className="flex items-center gap-2"><Search size={14}/> URL Shortener</span>
                                       <span className={result.ai_result?.url_flags?.shortener ? "text-orange-400" : "text-green-400"}>
                                           {result.ai_result?.url_flags?.shortener ? "Detected" : "Standard"}
                                       </span>
                                   </div>
                                </div>
                            )}
                        </div>
                    </div>
                    
                    {/* Live Preview / Screenshot */}
                    <div className="bg-black/40 p-8 rounded-[2.5rem] border border-white/5 relative group overflow-hidden">
                        <div className="flex items-center justify-between mb-6">
                            <h4 className="text-xl font-bold flex items-center gap-2">
                                <Eye size={20} className="text-purple-400" /> Source Preview
                            </h4>
                            <a href={result.url} target="_blank" rel="noopener noreferrer" className="text-xs text-gray-500 hover:text-white flex items-center gap-1">
                                Open Sandbox <ExternalLink size={12}/>
                            </a>
                        </div>
                        <div className="aspect-video bg-black rounded-2xl border border-white/10 overflow-hidden flex items-center justify-center relative">
                            {result.screenshot_url ? (
                                <img src={result.screenshot_url} alt="Site Preview" className="w-full h-full object-cover opacity-80 group-hover:opacity-100 transition-opacity" />
                            ) : (
                                <>
                                    <div className="absolute inset-0 bg-[url('https://www.transparenttextures.com/patterns/carbon-fibre.png')] opacity-20" />
                                    <div className="relative text-center p-6">
                                        <XCircle size={48} className="text-zinc-800 mx-auto mb-4" />
                                        <p className="text-sm text-zinc-600 font-medium">No live preview available for this endpoint</p>
                                    </div>
                                </>
                            )}
                        </div>
                        <div className="mt-4 flex flex-wrap gap-2">
                             {result.layer5_result?.login_form_suspicion > 0 && <span className="text-[10px] uppercase font-black bg-red-500/10 text-red-500 px-3 py-1 rounded-full border border-red-500/20">Deceptive Login Form</span>}
                             {result.layer5_result?.brand_impersonation_suspicion > 0 && <span className="text-[10px] uppercase font-black bg-orange-500/10 text-orange-500 px-3 py-1 rounded-full border border-orange-500/20">Brand Impersonation</span>}
                             {result.ssl_result?.domain_match === false && <span className="text-[10px] uppercase font-black bg-amber-500/10 text-amber-500 px-3 py-1 rounded-full border border-amber-500/20">Domain Mismatch</span>}
                        </div>
                    </div>
                </div>

                {/* 4. RECOMMENDED ACTIONS */}
                <div className="p-8 rounded-[2.5rem] bg-zinc-900 border border-purple-500/10 shadow-2xl">
                    <h4 className="text-xl font-bold mb-6 flex items-center gap-2">
                        <CheckCircle2 size={24} className="text-green-500" /> Recommended Actions
                    </h4>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                        <div className={`p-5 rounded-2xl border flex items-start gap-4 transition-all ${
                            result.threat_score > 50 ? "bg-red-500/5 border-red-500/20 opacity-100" : "bg-zinc-800/50 border-white/5 opacity-50"
                        }`}>
                            <AlertCircle className={result.threat_score > 50 ? "text-red-500" : "text-gray-600"} />
                            <div>
                                <h6 className="font-bold text-sm">Do Not Enter Credentials</h6>
                                <p className="text-xs text-gray-500 mt-1">This site shows active signs of data harvesting.</p>
                            </div>
                        </div>
                        <div className={`p-5 rounded-2xl border flex items-start gap-4 transition-all ${
                             result.threat_score > 30 ? "bg-orange-500/5 border-orange-500/20 opacity-100" : "bg-zinc-800/50 border-white/5 opacity-50"
                        }`}>
                            <ShieldAlert className={result.threat_score > 30 ? "text-orange-500" : "text-gray-600"} />
                            <div>
                                <h6 className="font-bold text-sm">Avoid Visiting Direct</h6>
                                <p className="text-xs text-gray-500 mt-1">Suspicious scripts or redirects detected.</p>
                            </div>
                        </div>
                        <div className="p-5 rounded-2xl bg-zinc-800/50 border border-white/5 flex items-start gap-4">
                            <ShieldCheck className="text-purple-500" />
                            <div>
                                <h6 className="font-bold text-sm">Report this Endpoint</h6>
                                <p className="text-xs text-gray-500 mt-1">Help global intelligence by flagging the threat.</p>
                            </div>
                        </div>
                    </div>
                </div>
                </motion.div>
            )}
            </AnimatePresence>
        </div>
      </motion.div>
    </section>
  );
}
