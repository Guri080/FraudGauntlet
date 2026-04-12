import { Navbar } from "@/components/landing/Navbar";
import { Hero } from "@/components/landing/Hero";
import { TrustStrip } from "@/components/landing/TrustStrip";
import { StatsRow } from "@/components/landing/StatsRow";
import { PipelineSection } from "@/components/landing/PipelineSection";
import { HowItWorks } from "@/components/landing/HowItWorks";
import { FraudCasesSection } from "@/components/landing/FraudCasesSection";
import { Footer } from "@/components/landing/Footer";

export default function Home() {
  return (
    <>
      <Navbar />
      <Hero />
      <TrustStrip />
      <StatsRow />
      <PipelineSection />
      <HowItWorks />
      <FraudCasesSection />
      <Footer />
    </>
  );
}
