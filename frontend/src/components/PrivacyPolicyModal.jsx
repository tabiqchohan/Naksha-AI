import React from 'react';
import PolicyCenterModal from './PolicyCenterModal';

export default function PrivacyPolicyModal({ isOpen, onClose }) {
  return <PolicyCenterModal isOpen={isOpen} onClose={onClose} initialTab="privacy" />;
}
