import { Button } from "@/components/ui/button";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { ArrowLeft, AlertTriangle, Info, Search } from "lucide-react";
import SchemeCard from "./SchemeCard";
import AshokaChakra from "./AshokaChakra";
import type { ApiResponse } from "@/pages/Index";

interface Props {
  results: ApiResponse;
  onReset: () => void;
}

const ResultsView = ({ results, onReset }: Props) => {
  const hasSchemes = results.top_schemes.length > 0 || results.other_schemes.length > 0;

  return (
    <div className="min-h-screen">
      <div className="h-1.5 w-full bg-gradient-to-r from-saffron via-background to-primary" />

      <div className="max-w-3xl mx-auto px-4 py-10">
        {/* Header */}
        <div className="flex items-center gap-3 mb-8">
          <AshokaChakra className="w-8 h-8" />
          <span className="text-sm font-semibold tracking-widest uppercase text-muted-foreground">
            AI Civic Assistant
          </span>
        </div>

        {/* Warnings */}
        {results.warnings?.length > 0 && (
          <div className="space-y-2 mb-6">
            {results.warnings.map((w, i) => (
              <Alert key={i} className="bg-warning border-warning text-warning-foreground">
                <AlertTriangle className="h-4 w-4" />
                <AlertDescription>{w}</AlertDescription>
              </Alert>
            ))}
          </div>
        )}

        {/* Reasoning */}
        {results.reasoning && (
          <div className="rounded-lg bg-info border border-info p-4 mb-8 flex gap-3">
            <Info className="w-5 h-5 text-info-foreground flex-shrink-0 mt-0.5" />
            <p className="text-sm text-info-foreground leading-relaxed">{results.reasoning}</p>
          </div>
        )}

        {hasSchemes ? (
          <>
            {/* Top Schemes */}
            {results.top_schemes.length > 0 && (
              <section className="mb-10">
                <h2 className="text-xl font-bold mb-4 flex items-center gap-2">
                  ⭐ Top Schemes For You
                </h2>
                <div className="space-y-4">
                  {results.top_schemes.map((s, i) => (
                    <div key={i} className="animate-fade-in" style={{ animationDelay: `${i * 0.1}s` }}>
                      <SchemeCard scheme={s} isTop />
                    </div>
                  ))}
                </div>
              </section>
            )}

            {/* Other Schemes */}
            {results.other_schemes.length > 0 && (
              <section className="mb-10">
                <h2 className="text-lg font-semibold mb-4 text-muted-foreground">Other Schemes</h2>
                <div className="space-y-3">
                  {results.other_schemes.map((s, i) => (
                    <div key={i} className="animate-fade-in" style={{ animationDelay: `${(results.top_schemes.length + i) * 0.1}s` }}>
                      <SchemeCard scheme={s} />
                    </div>
                  ))}
                </div>
              </section>
            )}
          </>
        ) : (
          /* Empty State */
          <div className="text-center py-20">
            <div className="inline-flex items-center justify-center w-20 h-20 rounded-full bg-muted mb-6">
              <Search className="w-10 h-10 text-muted-foreground" />
            </div>
            <h2 className="text-xl font-semibold mb-2">No Schemes Found</h2>
            <p className="text-muted-foreground">Try updating your profile details to find matching schemes.</p>
          </div>
        )}

        <div className="pt-4">
          <Button variant="outline" onClick={onReset} className="gap-2">
            <ArrowLeft className="w-4 h-4" /> Start Over
          </Button>
        </div>
      </div>
    </div>
  );
};

export default ResultsView;
