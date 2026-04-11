"use client";
import { motion } from "framer-motion";
import { Link2, Mail, MessageSquare, Zap, Shield } from "lucide-react";

const features = [
  {
    title: "Detect Suspicious URLs",
    description: "Real-time analysis of links using heuristic and AI models.",
    icon: Link2,
    className: "md:col-span-2",
  },
  {
    title: "Email Analysis",
    description: "Deep scan of email headers and content for phishing patterns.",
    icon: Mail,
    className: "md:col-span-1",
  },
  {
    title: "Message Detection",
    description: "Identify threats in SMS and instant messaging platforms.",
    icon: MessageSquare,
    className: "md:col-span-1",
  },
  {
    title: "AI-Powered Intelligence",
    description: "Leveraging advanced transformers for threat recognition.",
    icon: Zap,
    className: "md:col-span-1",
  },
  {
    title: "Multi-Channel Security",
    description: "Unified protection across all your communication channels.",
    icon: Shield,
    className: "md:col-span-1",
  },
];

export default function Features() {
  return (
    <section id="features" className="px-6 md:px-10 py-32 max-w-7xl mx-auto">
      <div className="flex flex-col md:flex-row justify-between items-end mb-12 gap-6">
        <div className="max-w-xl">
          <h2 className="text-4xl font-bold mb-4">Comprehensive Threat Protection</h2>
          <p className="text-gray-400">Our system integrates multiple detection engines to provide world-class security across different channels.</p>
        </div>
        <div className="bg-zinc-900 border border-white/5 px-6 py-3 rounded-full text-sm font-medium text-purple-400">
          Powered by Gemini AI & Heuristic Analysis
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {features.map((feature, index) => (
          <motion.div
            key={index}
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            transition={{ delay: index * 0.1 }}
            className={`bg-zinc-900 border border-white/5 p-8 rounded-3xl hover:border-purple-500/30 hover:shadow-purple-500/5 hover:shadow-2xl transition-all group ${feature.className || ""}`}
          >
            <div className="w-12 h-12 bg-purple-600/10 rounded-2xl flex items-center justify-center text-purple-500 mb-6 group-hover:scale-110 transition-transform">
              <feature.icon size={24} />
            </div>
            <h3 className="text-xl font-bold mb-2">{feature.title}</h3>
            <p className="text-gray-400 text-sm leading-relaxed">{feature.description}</p>
          </motion.div>
        ))}
      </div>
    </section>
  );
}
