import React, { useEffect, useState } from "react";
import axios from "axios";
import "./Tickets.css";

const Tickets = ({ env }) => {
  const [tasks, setTasks] = useState([]);
  const [error, setError] = useState(null);
  // Relative URL: the frontend's nginx proxies /api/dev/* -> backend-dev:3001
  // and /api/prod/* -> backend-prod:3002 over the Docker network, so this works
  // from any host/IP (localhost or an EC2 public IP) without CORS issues.
  const apiUrl = `/api/${env}/tickets`;
  useEffect(() => {
    setError(null);
    axios
      .get(apiUrl)
      .then((response) => setTasks(response.data.tasks))
      .catch((err) => {
        console.error("Error fetching data:", err);
        setError(`Could not reach the ${env} backend (${err.message})`);
      });
  }, [apiUrl, env]);

  return (
    <div className="tickets-container">
      <h1>{env.toUpperCase()} Tickets</h1>
      {error && <p className="error-message">{error}</p>}
      <div className="task-container">
        <div className="column completed">
          <h2>Completed Tickets</h2>
          <ul>
            {tasks.filter(task => task.completed).map((task, index) => (
              <li key={index} className="task-item">
                {task.title} ({task.description})
                <br />
                <span className="created-at">Created At: {task.created_at}</span>
              </li>
            ))}
          </ul>
        </div>
        <div className="column pending">
          <h2>Pending Tickets</h2>
          <ul>
            {tasks.filter(task => !task.completed).map((task, index) => (
              <li key={index} className="task-item">
                {task.title} ({task.description})
                <br />
                <span className="created-at">Created At: {task.created_at}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </div>
  );
};

export default Tickets;
