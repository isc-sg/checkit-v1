function fileSelected(input) {
    const submitBtn = document.getElementById("submitBtn");
    const filename = document.getElementById("filename");

    if (input.files.length > 0) {
        filename.textContent = input.files[0].name;
        filename.style.color = "white";
        submitBtn.style.display = "inline-block";
        submitBtn.style.color="white"
        filename.classList.add("filename-display"); 
    } else {
        filename.textContent = "";
    }
}