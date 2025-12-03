document.addEventListener("DOMContentLoaded", function() {
  const modal = document.getElementById("modal-cliente");
  const modalClose = document.getElementById("modal-close");
  const modalBackdrop = document.getElementById("modal-backdrop");
  const btnOpenAdd = document.getElementById("btn-open-add");
  const modalCancel = document.getElementById("modal-cancel");
  const modalTitle = document.getElementById("modal-title");
  const form = document.getElementById("form-cliente");
  const inputId = document.getElementById("cliente_id");
  const nombreInput = document.getElementById("nombre");
  const correoInput = document.getElementById("correo");
  const telefonoInput = document.getElementById("telefono");


   // --- PARTICLE EFFECT ---
  function spawnParticles(x, y, parent, color1="#00eaff", color2="#ff00ff", count=12) {
    for (let i=0;i<count;i++) {
      const p = document.createElement('span');
      p.className = 'particle';
      parent.appendChild(p);

      const angle = Math.random() * Math.PI * 2;
      const dist = 20 + Math.random()*60;
      const vx = Math.cos(angle) * dist;
      const vy = Math.sin(angle) * dist;

      p.style.left = x + 'px';
      p.style.top = y + 'px';
      p.style.background = `radial-gradient(circle at 30% 30%, ${color1}, ${color2})`;
      p.style.transform = `translate(0,0) scale(${0.6 + Math.random()*0.8})`;
      p.style.opacity = 1;

      // animate (simple)
      p.animate([
        { transform: `translate(0,0) scale(0.6)`, opacity: 1 },
        { transform: `translate(${vx}px, ${vy}px) scale(0.1)`, opacity: 0 }
      ], {
        duration: 600 + Math.random()*600,
        easing: 'cubic-bezier(.2,.8,.2,1)'
      });

      // remove after animation
      setTimeout(()=> p.remove(), 900);
    }
  }

  // attach to buttons with class .btn-with-particles
  document.querySelectorAll('.btn-with-particles').forEach(btn => {
    btn.addEventListener('click', function(e) {
      // spawn within button relative coords
      const rect = btn.getBoundingClientRect();
      const x = e.clientX - rect.left;
      const y = e.clientY - rect.top;
      // create container if not exist
      let container = btn.querySelector('.particle-layer');
      if (!container) {
        container = document.createElement('div');
        container.className = 'particle-layer';
        container.style.position = 'absolute';
        container.style.inset = '0';
        container.style.pointerEvents = 'none';
        container.style.overflow = 'visible';
        btn.style.position = 'relative';
        btn.appendChild(container);
      }
      spawnParticles(x, y, container);
    });
  });

  // small: make label float for prefilled inputs (if server rendered)
  document.querySelectorAll('.input-group input, .input-group select').forEach(inp => {
    // if has value, add focus styles by toggling a class to allow :not(:placeholder-shown) behavior
    if (inp.value && inp.value.trim() !== '') {
      inp.classList.add('has-value');
    }
    inp.addEventListener('input', function() {
      if (this.value && this.value.trim() !== '') this.classList.add('has-value');
      else this.classList.remove('has-value');
    });
  });

});


  function openModal() {
    modal.classList.add("show");
    modal.setAttribute("aria-hidden","false");
    // pequeño enfoque
    setTimeout(()=> nombreInput.focus(), 160);
  }
  function closeModal() {
    modal.classList.remove("show");
    modal.setAttribute("aria-hidden","true");
    inputId.value = "";
    form.action = "/add_cliente";
    modalTitle.textContent = "Nuevo cliente";
    nombreInput.value = "";
    correoInput.value = "";
    telefonoInput.value = "";
  }

  if (btnOpenAdd) {
    btnOpenAdd.addEventListener("click", function() {
      openModal();
    });
  }

  [modalClose, modalBackdrop, modalCancel].forEach(el => {
    if (el) el.addEventListener("click", closeModal);
  });

  // editar
  document.addEventListener("click", function(e) {
    const editBtn = e.target.closest(".edit-btn");
    if (editBtn) {
      const id = editBtn.dataset.id;
      fetch(`/cliente/json/${id}`)
        .then(r => r.json())
        .then(data => {
          if (data.error) {
            alert(data.error);
            return;
          }
          inputId.value = data.id;
          nombreInput.value = data.nombre;
          correoInput.value = data.correo;
          telefonoInput.value = data.telefono || "";
          modalTitle.textContent = "Editar cliente";
          form.action = `/edit_cliente/${data.id}`;
          openModal();
        })
        .catch(err => {
          console.error(err);
          alert("Error al obtener datos del cliente.");
        });
    }
  });

  // eliminar
  document.addEventListener("click", function(e) {
    const delBtn = e.target.closest(".delete-btn");
    if (delBtn) {
      const id = delBtn.dataset.id;
      if (!confirm("¿Seguro que deseas eliminar este cliente? Esta acción no se puede deshacer.")) return;
      fetch(`/delete_cliente/${id}`, { method: "POST", headers: {"Content-Type":"application/json"} })
        .then(r => r.json())
        .then(data => {
          if (data.ok) {
            const card = document.querySelector(`.card[data-id='${id}']`);
            if (card) {
              card.style.transition = "opacity .28s, transform .28s";
              card.style.opacity = 0;
              card.style.transform = "translateY(18px)";
              setTimeout(()=> card.remove(), 300);
            }
          } else {
            alert(data.error || "No se pudo eliminar.");
          }
        })
        .catch(err => {
          console.error(err);
          alert("Error al eliminar.");
        });
    }
  });


