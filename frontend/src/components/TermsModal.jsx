import React from 'react';
import PolicyCenterModal from './PolicyCenterModal';

export default function TermsModal({ isOpen, onClose }) {
  return <PolicyCenterModal isOpen={isOpen} onClose={onClose} initialTab="terms" />;
}
