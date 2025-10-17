const brandSelect = document.getElementById("brand");
const modelSelect = document.getElementById("model");
const variantSelect = document.getElementById("variant");
const bikeImg = document.getElementById("bike_img");
const bikeDetails = document.getElementById("bike-details");
const caption = document.querySelector(".caption");
const loanRange = document.getElementById("loan_amount");
const loanDisplay = document.getElementById("loan_display");
const monthsInput = document.getElementById("months");
const rateInput = document.getElementById("rate");
const calcBtn = document.getElementById("calcBtn");
const emiSpan = document.getElementById("emi");
const rateDisp = document.getElementById("rate_disp");
const durationDisp = document.getElementById("duration");
const loanDisp = document.getElementById("loan");
const interestDisp = document.getElementById("interest");
const totalDisp = document.getElementById("total");

const prevBtn = document.getElementById("prevColor");
const nextBtn = document.getElementById("nextColor");
const currentImageSpan = document.getElementById("currentImage");
const totalImagesSpan = document.getElementById("totalImages");
const submitApplicationBtn = document.getElementById("submitApplication");
const downloadPdfBtn = document.getElementById("downloadPdf");

// Bike images array & index
let bikeImages = [];
let currentIndex = 0;

// Update loan display
loanRange.addEventListener("input", () => {
    loanDisplay.innerText = `₹${Number(loanRange.value).toLocaleString()}`;
});
loanDisplay.innerText = `₹${Number(loanRange.value).toLocaleString()}`;

// Brand -> Model
brandSelect.addEventListener("change", () => {
    const brand = brandSelect.value;
    modelSelect.innerHTML = '<option value="">Select Model</option>';
    variantSelect.innerHTML = '<option value="">Select Variant</option>';
    bikeImg.src = "https://cdn.pixabay.com/photo/2016/03/27/19/51/cartoon-1280193_1280.png";
    caption.textContent = "Bike Preview";
    bikeImages = []; 
    currentIndex = 0;
    updateImageCounter();

    if (bikesData[brand]) {
        Object.keys(bikesData[brand]).forEach(model => {
            const opt = document.createElement("option");
            opt.value = model; opt.textContent = model;
            modelSelect.appendChild(opt);
        });
    }
});

// Model -> Variant & Bike Details
modelSelect.addEventListener("change", () => {
    const brand = brandSelect.value;
    const model = modelSelect.value;
    variantSelect.innerHTML = '<option value="">Select Variant</option>';
    bikeImages = []; 
    currentIndex = 0;

    // Populate variants
    if (model && bikesData[brand] && bikesData[brand][model]) {
        bikesData[brand][model].forEach(variant => {
            const opt = document.createElement("option");
            opt.value = variant; opt.textContent = variant;
            variantSelect.appendChild(opt);
        });
    }

    // Fetch details from Flask
    fetch('/bike_info', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({model})
    }).then(res => res.json())
    .then(data => {
        if(data.error){
            bikeDetails.innerHTML='<p>No details available.</p>';
            return;
        }
        
        // Create detailed bike information with big image
        bikeDetails.innerHTML = `
            <h2>${data.name}</h2>
            ${data.images && data.images.length > 0 ? 
                `<img src="${data.images[0]}" alt="${data.name}" style="max-width: 100%; height: 250px; object-fit: contain; border-radius: 12px; margin: 15px 0; background: #f8f9fa; padding: 10px;">` : 
                ''
            }
            <p><strong>💰 Price:</strong> ${data.price}</p>
            <p><strong>📈 EMI Starts:</strong> ${data.emi_start}</p>
            <p><strong>⚙️ Engine:</strong> ${data.engine}</p>
            ${data.power ? `<p><strong>🐎 Power:</strong> ${data.power}</p>` : ''}
            ${data.torque ? `<p><strong>💪 Torque:</strong> ${data.torque}</p>` : ''}
            ${data.mileage ? `<p><strong>⛽ Mileage:</strong> ${data.mileage}</p>` : ''}
            <div style="margin: 15px 0;">
                <strong>🌟 Highlights:</strong>
                <ul>
                    ${data.highlights.map(h => `<li>${h}</li>`).join('')}
                </ul>
            </div>
            <p style="background: #e8f5e8; padding: 10px; border-radius: 8px; border-left: 4px solid #4CAF50;">
                <strong>🎁 Special Offer:</strong> ${data.offers}
            </p>
        `;
        
        if(data.images && data.images.length > 0){
            bikeImages = data.images;
            currentIndex = 0;
            bikeImg.src = bikeImages[currentIndex];
            caption.textContent = model;
            updateImageCounter();
        }
    }).catch(err => console.error(err));
});

// Variant caption
variantSelect.addEventListener("change", () => {
    caption.textContent = variantSelect.value || modelSelect.value || "Bike Preview";
});

// Update image counter
function updateImageCounter() {
    currentImageSpan.textContent = bikeImages.length > 0 ? currentIndex + 1 : 0;
    totalImagesSpan.textContent = bikeImages.length;
}

// Arrow navigation
prevBtn.addEventListener("click", () => {
    if(bikeImages.length > 1){
        currentIndex = (currentIndex - 1 + bikeImages.length) % bikeImages.length;
        bikeImg.src = bikeImages[currentIndex];
        updateImageCounter();
    }
});

nextBtn.addEventListener("click", () => {
    if(bikeImages.length > 1){
        currentIndex = (currentIndex + 1) % bikeImages.length;
        bikeImg.src = bikeImages[currentIndex];
        updateImageCounter();
    }
});

// EMI Calculation
calcBtn.addEventListener("click", () => {
    const payload = {
        loan_amount: Number(loanRange.value),
        months: Number(monthsInput.value),
        rate: Number(rateInput.value)
    };
    fetch('/calculate', {
        method:'POST',
        headers:{'Content-Type':'application/json'},
        body: JSON.stringify(payload)
    }).then(res=>res.json())
    .then(data => {
        if(data.error) { 
            alert(data.error); 
            return; 
        }
        emiSpan.innerText = `₹${Number(data.emi).toLocaleString()}`;
        loanDisp.innerText = Number(payload.loan_amount).toLocaleString();
        interestDisp.innerText = Number(data.interest).toLocaleString();
        totalDisp.innerText = Number(data.total).toLocaleString();
        rateDisp.innerText = payload.rate;
        durationDisp.innerText = payload.months;
    }).catch(err => {
        console.error('Error calculating EMI:', err);
        alert('Error calculating EMI. Please try again.');
    });
});

// Save Application
submitApplicationBtn.addEventListener("click", () => {
    const applicationData = {
        name: document.getElementById('applicant_name').value,
        phone: document.getElementById('applicant_phone').value,
        email: document.getElementById('applicant_email').value,
        salary: document.getElementById('applicant_salary').value,
        aadhar_number: document.getElementById('aadhar_number').value,
        driving_license: document.getElementById('driving_license').value,
        brand: brandSelect.value,
        model: modelSelect.value,
        variant: variantSelect.value,
        loan_amount: Number(loanRange.value),
        months: Number(monthsInput.value),
        emi: parseFloat(emiSpan.innerText.replace('₹', '').replace(',', '')) || 0,
        interest: parseFloat(interestDisp.innerText.replace(',', '')) || 0,
        total: parseFloat(totalDisp.innerText.replace(',', '')) || 0
    };

    // Validate required fields
    if (!applicationData.name || !applicationData.phone || !applicationData.email || 
        !applicationData.salary || !applicationData.aadhar_number || !applicationData.driving_license) {
        alert('Please fill in all personal details and document information before submitting.');
        return;
    }

    if (!applicationData.brand || !applicationData.model) {
        alert('Please select a bike before submitting.');
        return;
    }

    // Create FormData for file upload
    const formData = new FormData();
    
    // Add all application data
    Object.keys(applicationData).forEach(key => {
        formData.append(key, applicationData[key]);
    });

    // Add files
    const aadharFile = document.getElementById('aadhar_file').files[0];
    const drivingLicenseFile = document.getElementById('driving_license_file').files[0];
    const salarySlipFile = document.getElementById('salary_slip_file').files[0];

    if (aadharFile) formData.append('aadhar', aadharFile);
    if (drivingLicenseFile) formData.append('driving_license', drivingLicenseFile);
    if (salarySlipFile) formData.append('salary_slip', salarySlipFile);

    // Show loading state
    submitApplicationBtn.disabled = true;
    submitApplicationBtn.textContent = 'Submitting...';

    fetch('/save_application', {
        method: 'POST',
        body: formData
    })
    .then(res => res.json())
    .then(data => {
        if (data.status === 'success') {
            alert('Application submitted successfully! Application ID: ' + data.id);
            
            // Show download PDF button
            if (downloadPdfBtn) {
                downloadPdfBtn.style.display = 'block';
                downloadPdfBtn.onclick = () => {
                    window.open(`/generate_pdf/${data.id}`, '_blank');
                };
            }
            
            // Reset form
            document.getElementById('applicant_name').value = '';
            document.getElementById('applicant_phone').value = '';
            document.getElementById('applicant_email').value = '';
            document.getElementById('applicant_salary').value = '';
            document.getElementById('aadhar_number').value = '';
            document.getElementById('driving_license').value = '';
            document.getElementById('aadhar_file').value = '';
            document.getElementById('driving_license_file').value = '';
            document.getElementById('salary_slip_file').value = '';
        } else {
            alert('Error: ' + data.error);
        }
    })
    .catch(err => {
        console.error('Error:', err);
        alert('Error submitting application. Please try again.');
    })
    .finally(() => {
        // Reset button state
        submitApplicationBtn.disabled = false;
        submitApplicationBtn.textContent = 'Submit Application';
    });
});

// Popular bikes click handler
document.querySelectorAll('.bike-item').forEach(item => {
    item.addEventListener('click', () => {
        const model = item.dataset.model;
        // Find and select the corresponding brand and model
        for (const [brand, models] of Object.entries(bikesData)) {
            if (Object.keys(models).includes(model)) {
                brandSelect.value = brand;
                // Trigger change event to populate models
                brandSelect.dispatchEvent(new Event('change'));
                // Set model after a small delay to ensure options are populated
                setTimeout(() => {
                    modelSelect.value = model;
                    modelSelect.dispatchEvent(new Event('change'));
                }, 100);
                break;
            }
        }
    });
});

// Initialize image counter
updateImageCounter();

// Add keyboard navigation for arrows
document.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft') {
        prevBtn.click();
    } else if (e.key === 'ArrowRight') {
        nextBtn.click();
    }
});