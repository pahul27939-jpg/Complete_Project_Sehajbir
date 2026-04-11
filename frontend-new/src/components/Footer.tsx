export default function Footer() {
  return (
    <footer className="border-t border-white/5 py-16 px-10">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row justify-between items-center gap-8">
        <div className="text-left">
          <h2 className="text-xl font-bold text-white mb-2">PhishGuard</h2>
          <p className="text-gray-500 text-sm">Advanced Cybersecurity Project &copy; 2026</p>
        </div>

        <div className="flex gap-10 text-sm text-gray-400">
          <a href="#" className="hover:text-purple-400 transition-colors">Privacy</a>
          <a href="#" className="hover:text-purple-400 transition-colors">Terms</a>
          <a href="#" className="hover:text-purple-400 transition-colors">Documentation</a>
          <a href="#" className="hover:text-purple-400 transition-colors">Contact</a>
        </div>
      </div>
      
      <div className="mt-12 text-center text-xs text-zinc-700 tracking-widest uppercase">
        Built for Cybersecurity Excellence
      </div>
    </footer>
  );
}
