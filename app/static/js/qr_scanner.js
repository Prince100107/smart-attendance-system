// QR Code Camera Scanner Logic for Students

document.addEventListener('DOMContentLoaded', function() {
    const scannerContainer = document.getElementById('qr-reader');
    if (!scannerContainer) return;

    const resultBox = document.getElementById('scan-result');
    const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');

    let html5QrcodeScanner = null;
    let isProcessing = false;

    function onScanSuccess(decodedText, decodedResult) {
        if (isProcessing) return;
        isProcessing = true;

        if (html5QrcodeScanner) {
            html5QrcodeScanner.pause(true);
        }

        resultBox.innerHTML = `<div class="alert alert-info"><i class="bi bi-hourglass-split"></i> Submitting attendance...</div>`;

        const deviceTraits = window.getStudentDeviceTraits ? window.getStudentDeviceTraits() : {};

        fetch('/student/submit-qr', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': csrfToken
            },
            body: JSON.stringify({
                qr_payload: decodedText,
                device_data: deviceTraits
            })
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                resultBox.innerHTML = `
                    <div class="alert alert-success">
                        <i class="bi bi-check-circle-fill"></i> <strong>SUCCESS!</strong> ${data.message}
                    </div>`;
            } else {
                resultBox.innerHTML = `
                    <div class="alert alert-danger">
                        <i class="bi bi-exclamation-triangle-fill"></i> <strong>FAILED:</strong> ${data.message}
                    </div>`;
                setTimeout(() => {
                    isProcessing = false;
                    if (html5QrcodeScanner) html5QrcodeScanner.resume();
                }, 3000);
            }
        })
        .catch(err => {
            resultBox.innerHTML = `
                <div class="alert alert-danger">
                    <i class="bi bi-x-circle-fill"></i> <strong>Error:</strong> Network issue submitting attendance.
                </div>`;
            setTimeout(() => {
                isProcessing = false;
                if (html5QrcodeScanner) html5QrcodeScanner.resume();
            }, 3000);
        });
    }

    function onScanFailure(error) {
        // Handle scan errors gracefully without spamming UI
    }

    if (window.Html5QrcodeScanner) {
        html5QrcodeScanner = new Html5QrcodeScanner(
            "qr-reader",
            { fps: 10, qrbox: { width: 250, height: 250 } },
            /* verbose= */ false
        );
        html5QrcodeScanner.render(onScanSuccess, onScanFailure);
    }
});
