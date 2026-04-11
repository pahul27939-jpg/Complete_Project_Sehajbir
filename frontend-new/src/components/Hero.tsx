"use client";
import { motion } from "framer-motion";

export default function Hero() {
  const scrollToScanner = () => {
    document.getElementById("scanner")?.scrollIntoView({ behavior: "smooth" });
  };

  const scrollToFeatures = () => {
    document.getElementById("features")?.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <section className="text-center py-24 md:py-32 px-4 relative overflow-hidden">
      {/* Background decoration */}
      <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[500px] h-[500px] bg-purple-600/10 blur-[120px] rounded-full -z-10" />
      
      <motion.h1
        initial={{ opacity: 0, y: 40 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        transition={{ duration: 0.8, ease: "easeOut" }}
        className="text-5xl md:text-7xl font-extrabold tracking-tight"
      >
        Detect Phishing <span className="gradient-text">Instantly</span> 🛡️
      </motion.h1>

      <motion.p 
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        transition={{ duration: 0.8, delay: 0.2, ease: "easeOut" }}
        className="mt-6 text-gray-400 max-w-xl mx-auto text-lg md:text-xl font-light leading-relaxed"
      >
        Enter a suspicious link, email, or message and analyze it instantly with our multi-channel threat intelligence system.
      </motion.p>
      
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true }}
        transition={{ duration: 0.8, delay: 0.4, ease: "easeOut" }}
        className="mt-10 flex justify-center gap-4"
      >
        <button 
          onClick={scrollToScanner}
          className="bg-purple-600 hover:bg-purple-700 hover-glow px-8 py-4 rounded-xl font-bold transition-all"
        >
          Get Started
        </button>
        <button 
          onClick={scrollToFeatures}
          className="bg-zinc-900 hover:bg-zinc-800 border border-white/5 px-8 py-4 rounded-xl font-bold transition-all"
        >
          View Features
        </button>
      </motion.div>
    </section>
  );
}
