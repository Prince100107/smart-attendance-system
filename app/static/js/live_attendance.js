// Live Faculty Session Monitor & Dynamic QR Refresher

document.addEventListener('DOMContentLoaded', function() {
    const sessionContainer = document.getElementById('live-session-container');
    if (!sessionContainer) return;

    const sessionId = sessionContainer.dataset.sessionId;
    const qrImageElem = document.getElementById('qr-image');
    const timerElem = document.getElementById('countdown-timer');
    const attendanceTableBody = document.getElementById('attendance-table-body');
    const studentCountBadge = document.getElementById('present-count');

    let remainingSeconds = parseInt(sessionContainer.dataset.remainingSec || '30');

    // 1. Countdown & QR Code Refresh Loop
    setInterval(function() {
        if (remainingSeconds > 0) {
            remainingSeconds--;
            if (timerElem) timerElem.textContent = `${remainingSeconds}s`;
        } else {
            fetchNewQR();
        }
    }, 1000);

    function fetchNewQR() {
        fetch(`/faculty/session/${sessionId}/get-qr`)
            .then(res => res.json())
            .then(data => {
                if (data.status === 'success' && data.qr_image) {
                    if (qrImageElem) {
                        qrImageElem.src = `data:image/png;base64,${data.qr_image}`;
                    }
                    remainingSeconds = data.remaining_seconds || 30;
                    if (timerElem) timerElem.textContent = `${remainingSeconds}s`;
                }
            })
            .catch(err => console.error("Error fetching QR refresh:", err));
    }

    // 2. SocketIO Realtime Attendance Listener
    if (typeof io !== 'undefined') {
        const socket = io();

        socket.on('new_attendance', function(data) {
            if (attendanceTableBody) {
                const row = document.createElement('tr');
                row.className = 'table-success fade-in';
                row.innerHTML = `
                    <td><span class="badge bg-success">PRESENT</span></td>
                    <td><strong>${data.roll_number}</strong></td>
                    <td>${data.student_name}</td>
                    <td>${data.timestamp}</td>
                    <td><span class="badge bg-info">QR Verification</span></td>
                `;
                attendanceTableBody.insertBefore(row, attendanceTableBody.firstChild);

                if (studentCountBadge) {
                    const currentCount = parseInt(studentCountBadge.textContent || '0');
                    studentCountBadge.textContent = currentCount + 1;
                }
            }
        });
    }
});
