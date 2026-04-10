import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ExternalLink, Star } from "lucide-react";

interface Scheme {
  name: string;
  benefits: string;
  reason: string;
  next_steps: string[];
  apply_link: string;
}

interface SchemeCardProps {
  scheme: Scheme;
  isTop?: boolean;
}

const SchemeCard = ({ scheme, isTop = false }: SchemeCardProps) => (
  <Card
    className={`transition-all duration-200 hover:shadow-lg ${
      isTop
        ? "border-2 border-primary shadow-md"
        : "border border-border"
    }`}
  >
    <CardHeader className="pb-3">
      <div className="flex items-start justify-between gap-3">
        <CardTitle className="text-lg leading-snug">{scheme.name}</CardTitle>
        {isTop && (
          <Star className="w-5 h-5 text-gold fill-gold flex-shrink-0 mt-0.5" />
        )}
      </div>
      {scheme.benefits && (
        <Badge className="w-fit bg-saffron text-accent-foreground font-semibold text-sm px-3 py-1">
          {scheme.benefits}
        </Badge>
      )}
    </CardHeader>
    <CardContent className="space-y-4">
      <div>
        <p className="text-sm font-semibold text-muted-foreground mb-1">Why you qualify</p>
        <p className="text-sm leading-relaxed">{scheme.reason}</p>
      </div>

      {scheme.next_steps?.length > 0 && (
        <div>
          <p className="text-sm font-semibold text-muted-foreground mb-2">Next Steps</p>
          <ol className="list-decimal list-inside space-y-1">
            {scheme.next_steps.map((step, i) => (
              <li key={i} className="text-sm leading-relaxed">{step}</li>
            ))}
          </ol>
        </div>
      )}

      {scheme.apply_link && (
        <Button asChild className="w-full bg-primary hover:bg-green-deep">
          <a href={scheme.apply_link} target="_blank" rel="noopener noreferrer">
            Apply Now <ExternalLink className="w-4 h-4 ml-2" />
          </a>
        </Button>
      )}
    </CardContent>
  </Card>
);

export default SchemeCard;
