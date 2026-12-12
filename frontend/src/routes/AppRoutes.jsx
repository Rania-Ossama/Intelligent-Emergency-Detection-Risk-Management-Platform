import { Routes, Route } from 'react-router';
import MainLayout from '../layouts/MainLayout';
import HomePage from '../features/home/pages/HomePage';
import FindPage from '../features/find/pages/FindPage';
import HospitalDetailsPage from '../features/find/pages/HospitalDetailsPage';
import RequestPage from '../features/request/pages/RequestPage';
import AccountPage from '../features/account/pages/AccountPage';
import NotFoundPage from './NotFoundPage';
export default function AppRoutes() {
  return <Routes><Route element={<MainLayout />}><Route index element={<HomePage />} /><Route path="find" element={<FindPage />} /><Route path="find/hospital/:hospitalId" element={<HospitalDetailsPage />} /><Route path="request" element={<RequestPage />} /><Route path="account" element={<AccountPage />} /><Route path="*" element={<NotFoundPage />} /></Route></Routes>;
}
