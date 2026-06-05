import React from 'react';
import ReactMarkdown from 'react-markdown';
import '../css/Report.css'; // Import the styles

const SummaryReport = ({ reportText }) => {
  if (!reportText) return null;

  return (
    <>
      <h2 className='text-center'> Conversation Summary</h2>
      <div className="doctor-report-container">

          <div className="student-report p-4 border rounded bg-light">
              <ReactMarkdown>{reportText}</ReactMarkdown>
          </div>
      </div>
    </>
  );
};

export default SummaryReport;