window.addEventListener('load', function () {
    const canvas = document.getElementById('imageCanvas');
    const ctx = canvas.getContext('2d');
    const gridSize = 8;
    let selected = new Set(preSelectedRegions);
    let showingLastLog = false;
    let imageDrawProps = { x: 0, y: 0, width: 0, height: 0 };

    const image = new Image();
    image.src = base64Image;

    function redraw() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(image, imageDrawProps.x, imageDrawProps.y, imageDrawProps.width, imageDrawProps.height);
        drawGrid();
        highlightSelected();
    }

    function drawGrid() {
        const cellWidth = canvas.width / gridSize;
        const cellHeight = canvas.height / gridSize;

        ctx.strokeStyle = 'white';
        for (let i = 0; i <= gridSize; i++) {
            ctx.beginPath();
            ctx.moveTo(i * cellWidth, 0);
            ctx.lineTo(i * cellWidth, canvas.height);
            ctx.stroke();

            ctx.beginPath();
            ctx.moveTo(0, i * cellHeight);
            ctx.lineTo(canvas.width, i * cellHeight);
            ctx.stroke();
        }
    }

   function highlightSelected() {

    const cellWidth = canvas.width / gridSize;
    const cellHeight = canvas.height / gridSize;

    ctx.font = '14px Arial';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';

    // User-selected regions (green)
    selected.forEach(index => {
        const row = Math.floor(index / gridSize);
        const col = index % gridSize;
        const regionId = index + 1;
        const score = regionScores[index] ?? 0;

        ctx.fillStyle = 'rgba(0, 255, 0, 0.4)';
        ctx.fillRect(col * cellWidth, row * cellHeight, cellWidth, cellHeight);

        ctx.fillStyle = 'black';
        ctx.fillText(`${score.toFixed(2)}`, col * cellWidth + cellWidth / 2, row * cellHeight + cellHeight / 2);
    });

    // Log overlays (red and blue)
    if (showingLastLog) {
        highRegions.forEach(regionId => {
            const index = regionId - 1;
            if (selected.has(index)) return;
            const row = Math.floor(index / gridSize);
            const col = index % gridSize;
            const score = regionScores[index] ?? 0;

            ctx.fillStyle = 'rgba(0, 0, 255, 0.4)';
            ctx.fillRect(col * cellWidth, row * cellHeight, cellWidth, cellHeight);
            ctx.fillStyle = 'white';
            ctx.fillText(`${score.toFixed(2)}`, col * cellWidth + cellWidth / 2, row * cellHeight + cellHeight / 2);
        });

        lowRegions.forEach(regionId => {
            const index = regionId - 1;
            if (selected.has(index)) return;
            const row = Math.floor(index / gridSize);
            const col = index % gridSize;
            const score = regionScores[index] ?? 0;

            ctx.fillStyle = 'rgba(255, 0, 0, 0.4)';
            ctx.fillRect(col * cellWidth, row * cellHeight, cellWidth, cellHeight);
            ctx.fillStyle = 'white';
            ctx.fillText(`${score.toFixed(2)}`, col * cellWidth + cellWidth / 2, row * cellHeight + cellHeight / 2);
        });
    }
}


    image.onload = () => {
        const aspectRatio = image.height / image.width;
        const minCanvasWidth = Math.floor(window.innerWidth * 0.5);
        canvas.width = minCanvasWidth;
        canvas.height = Math.round(minCanvasWidth * aspectRatio);

        imageDrawProps = {
            x: 0,
            y: 0,
            width: canvas.width,
            height: canvas.height
        };

        redraw();
    };

    document.getElementById('toggleLastLog').addEventListener('click', function () {
        showingLastLog = !showingLastLog;
         console.log('Toggled Log View:', showingLastLog);
        redraw();
    });

    canvas.addEventListener('click', function (e) {
        const rect = canvas.getBoundingClientRect();
        const x = e.clientX - rect.left;
        const y = e.clientY - rect.top;

        const cellWidth = canvas.width / gridSize;
        const cellHeight = canvas.height / gridSize;

        const col = Math.floor(x / cellWidth);
        const row = Math.floor(y / cellHeight);
        const index = row * gridSize + col;

        if (selected.has(index)) {
            selected.delete(index);
        } else {
            selected.add(index);
        }

        redraw();
    });

    window.updateRegions = function () {
        const container = document.getElementById('regions_container');
        container.innerHTML = '';
        [...selected].forEach(i => {
            const input = document.createElement('input');
            input.type = 'hidden';
            input.name = 'regions';
            input.value = (i + 1).toString();
            container.appendChild(input);
        });
    };
});
