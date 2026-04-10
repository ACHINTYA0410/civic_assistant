import { useState } from "react";
import { Card, CardContent } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { Loader2, ArrowRight, AlertCircle } from "lucide-react";
import AshokaChakra from "./AshokaChakra";
import { INDIAN_STATES, CATEGORIES, GENDERS } from "@/lib/constants";
import type { FormData } from "@/pages/Index";

interface Props {
  onSubmit: (data: FormData) => void;
  loading: boolean;
  error: string;
}

const InputForm = ({ onSubmit, loading, error }: Props) => {
  const [form, setForm] = useState<FormData>({
    name: "", age: "", income: "", state: "", category: "", gender: "",
  });
  const [errors, setErrors] = useState<Record<string, string>>({});

  const validate = () => {
    const e: Record<string, string> = {};
    if (!form.age || Number(form.age) <= 0) e.age = "Please enter a valid age";
    if (!form.income || Number(form.income) < 0) e.income = "Please enter a valid income";
    if (!form.state) e.state = "Please select your state";
    if (!form.category) e.category = "Please select a category";
    setErrors(e);
    return Object.keys(e).length === 0;
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (validate()) onSubmit(form);
  };

  const set = (field: keyof FormData, value: string) =>
    setForm((p) => ({ ...p, [field]: value }));

  return (
    <div className="min-h-screen flex flex-col">
      {/* Decorative top bar */}
      <div className="h-1.5 w-full bg-gradient-to-r from-saffron via-background to-primary" />

      <div className="flex-1 flex flex-col items-center justify-center px-4 py-12">
        {/* Hero */}
        <div className="text-center mb-8 max-w-2xl animate-fade-in">
          <div className="flex items-center justify-center gap-3 mb-4">
            <AshokaChakra className="w-10 h-10" />
            <span className="text-sm font-semibold tracking-widest uppercase text-muted-foreground">
              AI Civic Assistant
            </span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-bold leading-tight mb-3">
            Find Government Schemes You Qualify For
          </h1>
          <p className="text-muted-foreground text-lg">
            Answer a few questions and we'll match you to the right schemes
          </p>
        </div>

        {/* Form Card */}
        <Card className="w-full max-w-lg shadow-xl animate-fade-in" style={{ animationDelay: "0.15s" }}>
          <CardContent className="pt-6">
            <form onSubmit={handleSubmit} className="space-y-5">
              {/* Name */}
              <div className="space-y-1.5">
                <Label htmlFor="name">Name <span className="text-muted-foreground text-xs">(optional)</span></Label>
                <Input id="name" placeholder="Your name" value={form.name} onChange={(e) => set("name", e.target.value)} />
              </div>

              {/* Age + Income row */}
              <div className="grid grid-cols-2 gap-4">
                <div className="space-y-1.5">
                  <Label htmlFor="age">Age *</Label>
                  <Input id="age" type="number" min={1} placeholder="e.g. 25" value={form.age} onChange={(e) => set("age", e.target.value)} />
                  {errors.age && <p className="text-destructive text-xs">{errors.age}</p>}
                </div>
                <div className="space-y-1.5">
                  <Label htmlFor="income">Annual Income (₹) *</Label>
                  <Input id="income" type="number" min={0} placeholder="e.g. 250000" value={form.income} onChange={(e) => set("income", e.target.value)} />
                  {errors.income && <p className="text-destructive text-xs">{errors.income}</p>}
                </div>
              </div>

              {/* State */}
              <div className="space-y-1.5">
                <Label>State *</Label>
                <Select value={form.state} onValueChange={(v) => set("state", v)}>
                  <SelectTrigger><SelectValue placeholder="Select your state" /></SelectTrigger>
                  <SelectContent>
                    {INDIAN_STATES.map((s) => (
                      <SelectItem key={s} value={s}>{s}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                {errors.state && <p className="text-destructive text-xs">{errors.state}</p>}
              </div>

              {/* Category */}
              <div className="space-y-1.5">
                <Label>Category *</Label>
                <Select value={form.category} onValueChange={(v) => set("category", v)}>
                  <SelectTrigger><SelectValue placeholder="Select category" /></SelectTrigger>
                  <SelectContent>
                    {CATEGORIES.map((c) => (
                      <SelectItem key={c.value} value={c.value}>{c.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
                {errors.category && <p className="text-destructive text-xs">{errors.category}</p>}
              </div>

              {/* Gender */}
              <div className="space-y-1.5">
                <Label>Gender <span className="text-muted-foreground text-xs">(optional)</span></Label>
                <Select value={form.gender} onValueChange={(v) => set("gender", v)}>
                  <SelectTrigger><SelectValue placeholder="Select gender" /></SelectTrigger>
                  <SelectContent>
                    {GENDERS.map((g) => (
                      <SelectItem key={g.value} value={g.value}>{g.label}</SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>

              {error && (
                <Alert variant="destructive">
                  <AlertCircle className="h-4 w-4" />
                  <AlertDescription>{error}</AlertDescription>
                </Alert>
              )}

              <Button type="submit" disabled={loading} className="w-full h-12 text-base bg-primary hover:bg-green-deep">
                {loading ? (
                  <><Loader2 className="w-5 h-5 mr-2 animate-spin" /> Finding schemes...</>
                ) : (
                  <>Find My Schemes <ArrowRight className="w-5 h-5 ml-2" /></>
                )}
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default InputForm;
