export default function Navbar() {
  const scrollToScanner = () => {
    document.getElementById("scanner")?.scrollIntoView({ behavior: "smooth" });
  };

  return (
    <nav className="flex justify-between items-center px-6 md:px-10 py-6 backdrop-blur-md sticky top-0 z-50 border-b border-white/5">
      <h1 
        className="text-xl font-bold text-white tracking-tight cursor-pointer"
        onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
      >
        Phish<span className="text-purple-500">Guard</span>
      </h1>

      <button 
        onClick={scrollToScanner}
        className="bg-purple-600 hover:bg-purple-700 hover-glow px-4 py-2 rounded-lg text-sm font-medium transition-colors"
      >
        Try Now
      </button>
    </nav>
  );
}
