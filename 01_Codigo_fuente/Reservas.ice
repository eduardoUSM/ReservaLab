module ReservaLab
{
    // Cada bloque corresponde a una hora de la jornada.
    struct Bloque
    {
        string sala;
        string hora;       // Hora de inicio en formato HH:MM.
        bool disponible;
    }

    sequence<Bloque> ListaBloques;

    interface ServicioReservas
    {
        // RF01. Muestra los bloques libres y ocupados sin identificar al titular.
        ListaBloques consultarDisponibilidad();

        // RF02. Solo una solicitud puede obtener el mismo bloque.
        string reservar(string sala, string hora, string idEstudiante);

        // RF03. Solo se libera el bloque si el ID coincide con el del titular.
        string cancelar(string sala, string hora, string idEstudiante);
    }
}
