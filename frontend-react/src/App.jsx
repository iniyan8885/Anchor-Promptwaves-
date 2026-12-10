import { BrowserRouter, Route, Routes } from 'react-router-dom';
import Header from './components/Header';
import Judge from './pages/Judge';
import Research from './pages/Research';

export default function App() {
  return (
    <BrowserRouter>
      <Header />
      <Routes>
        <Route path="/" element={<Research />} />
        <Route path="/research" element={<Research />} />
        <Route path="/judge" element={<Judge />} />
      </Routes>
    </BrowserRouter>
  );
}
