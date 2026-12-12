import { BrowserRouter, Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { Agents } from "./pages/Agents";
import { AssessmentDetail } from "./pages/AssessmentDetail";
import { Assessments } from "./pages/Assessments";
import { AttackLibrary } from "./pages/AttackLibrary";
import { Auth } from "./pages/Auth";
import { Overview } from "./pages/Overview";

export function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route index element={<Overview />} />
          <Route path="auth" element={<Auth />} />
          <Route path="agents" element={<Agents />} />
          <Route path="assessments" element={<Assessments />} />
          <Route path="assessments/:id" element={<AssessmentDetail />} />
          <Route path="attacks" element={<AttackLibrary />} />
          <Route path="*" element={<p className="muted">Page not found.</p>} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
