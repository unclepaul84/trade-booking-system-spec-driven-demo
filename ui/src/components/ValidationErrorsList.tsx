import React from 'react';

interface ValidationErrorsListProps {
  errors: string[] | null | undefined;
}

export const ValidationErrorsList: React.FC<ValidationErrorsListProps> = ({ errors }) => {
  if (!errors || errors.length === 0) {
    return <span style={{ color: '#22c55e' }}>No validation errors</span>;
  }

  return (
    <ul style={{ margin: '4px 0', paddingLeft: 20 }}>
      {errors.map((err, idx) => (
        <li key={idx} style={{ color: '#ef4444', marginBottom: 2 }}>
          {err}
        </li>
      ))}
    </ul>
  );
};

export default ValidationErrorsList;
