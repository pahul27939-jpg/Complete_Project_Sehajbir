"use client";
import { motion } from "framer-motion";
import { ShieldCheck, ArrowRight } from "lucide-react";

export default function Demo() {
  return (
    <section className="py-24 text-center px-4 bg-zinc-900/30">
      <h2 className="text-3xl md:text-4xl font-bold mb-12">See it in Action</h2>

      <div className="flex justify-center flex-col items-center gap-8">
        <motion.div 
          initial={{ opacity: 0, scale: 0.9 }}
          whileInView={{ opacity: 1, scale: 1 }}
          viewport={{ once: true }}
          className="bg-black border border-white/5 p-8 md:p-12 rounded-[2.5rem] shadow-2xl relative max-w-2xl w-full"
        >
          <div className="absolute top-6 left-1/2 -translate-x-1/2 w-32 h-1 bg-zinc-800 rounded-full" />
          
          <div className="mt-8 flex flex-col items-start text-left space-y-4">
            <div className="bg-zinc-900 p-4 rounded-2xl w-full border border-white/5">
              <p className="text-sm text-gray-500 mb-1">Check content</p>
              <p className="font-mono text-purple-400 break-all">https://secure-login.verification-service.com/update</p>
            </div>
            
            <div className="flex items-center gap-4 w-full">
              <div className="h-[1px] bg-zinc-800 flex-1" />
              <ArrowRight className="text-gray-600" />
              <div className="h-[1px] bg-zinc-800 flex-1" />
            </div>

            <div className="bg-red-500/10 border border-red-500/20 p-6 rounded-2xl w-full flex items-center justify-between">
              <div>
                <p className="text-red-500 font-bold text-xl flex items-center gap-2">
                  <span>Detected: Phishing</span>
                </p>
                <p className="text-red-500/60 text-sm mt-1">High confidence threat match.</p>
              </div>
              <div className="w-12 h-12 bg-red-500/20 rounded-full flex items-center justify-center text-red-500">
                <ShieldCheck />
              </div>
            </div>
          </div>
        </motion.div>
        
        <p className="text-gray-500 max-w-lg italic">
          "Our system provides instant results by aggregating data from multiple security feeds and cross-referencing with our proprietary AI models."
        </p>
      </div>
    </section>
  );
}
