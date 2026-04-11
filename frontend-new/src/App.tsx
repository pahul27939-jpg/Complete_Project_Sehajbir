import Navbar from "@/components/Navbar";
import Hero from "@/components/Hero";
import Scanner from "@/components/Scanner";
import Features from "@/components/Features";
import Demo from "@/components/Demo";
import Footer from "@/components/Footer";

function App() {
  return (
    <main className="bg-black text-white min-h-screen selection:bg-purple-500/30">
      <Navbar />
      <Hero />
      <div className="container mx-auto px-4">
        <Scanner />
        <Features />
        <Demo />
      </div>
      <Footer />
    </main>
  );
}

export default App;
